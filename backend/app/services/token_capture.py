"""
Captura automática de sessão DED+ via undetected_chromedriver.
Abre o Chrome com perfil persistente, aguarda login manual (se necessário),
intercepta o token e mantém o navegador aberto para preservar a sessão.
"""

import json
import logging
import random
import threading
import time
from pathlib import Path
from typing import Any

from app.core import session

logger = logging.getLogger(__name__)

PROFILE_DIR = str(Path(__file__).parent.parent.parent / "chrome_profile")
DED_URL = "https://dedmais.educacao.mg.gov.br/"
TIMEOUT_SEGUNDOS = 300

_state: dict[str, Any] = {
    "running": False,
    "message": "",
    "success": False,
    "browser_open": False,
}

_driver: Any = None
_stop_event = threading.Event()


def get_state() -> dict:
    return dict(_state)


def _update(
    message: str,
    running: bool = True,
    success: bool = False,
    browser_open: bool = False,
) -> None:
    _state["running"] = running
    _state["message"] = message
    _state["success"] = success
    _state["browser_open"] = browser_open


def fechar_browser() -> None:
    global _driver
    _stop_event.set()
    if _driver is not None:
        try:
            _driver.quit()
        except Exception as e:
            logger.warning("Erro ao fechar driver: %s", e)
        _driver = None
    _update("Navegador fechado.", running=False, success=False, browser_open=False)


def _scan_logs(driver: Any) -> str | None:
    """Lê os CDP performance logs do Chrome procurando Bearer token em requisições ao DED+."""
    try:
        logs = driver.get_log("performance")
    except Exception as e:
        logger.debug("Erro ao ler performance logs: %s", e)
        return None

    for entry in logs:
        try:
            msg = json.loads(entry["message"])["message"]
            method = msg.get("method", "")

            if method == "Network.requestWillBeSent":
                params = msg.get("params", {})
                url = params.get("request", {}).get("url", "")
                if "dedmais.educacao.mg.gov.br" not in url:
                    continue
                headers = params.get("request", {}).get("headers", {})
                for k, v in headers.items():
                    if k.lower() == "authorization" and v.lower().startswith("bearer "):
                        return v

            elif method == "Network.requestWillBeSentExtraInfo":
                headers = msg.get("params", {}).get("headers", {})
                for k, v in headers.items():
                    if k.lower() == "authorization" and v.lower().startswith("bearer "):
                        return v

        except Exception:
            continue

    return None


def _scan_js_storage(driver: Any) -> str | None:
    """Fallback: procura JWT diretamente no localStorage/sessionStorage da página."""
    try:
        return driver.execute_script("""
            function scan(obj, depth) {
                if (depth > 3 || !obj) return null;
                if (typeof obj === 'string' && obj.startsWith('eyJ')) return 'Bearer ' + obj;
                if (typeof obj === 'object') {
                    for (let k of Object.keys(obj)) {
                        let r = scan(obj[k], depth + 1);
                        if (r) return r;
                    }
                }
                return null;
            }
            for (let store of [localStorage, sessionStorage]) {
                for (let key of Object.keys(store)) {
                    let val = store.getItem(key);
                    if (!val) continue;
                    if (val.startsWith('eyJ')) return 'Bearer ' + val;
                    try { let r = scan(JSON.parse(val), 0); if (r) return r; } catch {}
                }
            }
            return null;
        """)
    except Exception as e:
        logger.warning("_scan_js_storage falhou: %s", e)
        return None


def _monitorar_browser(driver: Any) -> None:
    """
    Mantém o Chrome aberto e monitora se o professor o fechou.
    Roda após a captura bem-sucedida do token, dentro da mesma thread.
    """
    _state["browser_open"] = True

    while not _stop_event.wait(timeout=5):
        try:
            _ = driver.current_url
        except Exception:
            _update(
                "Navegador fechado. Clique em Iniciar para reconectar.",
                running=False, success=False, browser_open=False,
            )
            return

    _state["browser_open"] = False


def _captura_ok(driver: Any, token: str | None) -> bool:
    """Registra o token capturado e inicia o monitoramento. Retorna True se token válido."""
    if not token:
        return False
    session.salvar_token(token)
    _update("Conectado — mantenha o DED+ aberto.", running=False, success=True)
    _monitorar_browser(driver)
    return True


def iniciar_captura() -> None:
    """Roda em thread dedicada. Abre o Chrome, espera login, captura token e fica monitorando."""
    global _driver

    if _state["running"]:
        return

    if _driver is not None:
        try:
            _driver.quit()
        except Exception as e:
            logger.warning("Erro ao encerrar driver anterior: %s", e)
        _driver = None
        _state["browser_open"] = False

    _stop_event.clear()
    _update("Abrindo o sistema...")

    try:
        import undetected_chromedriver as uc
    except ImportError:
        _update(
            "undetected-chromedriver não instalado. "
            "Execute: pip install undetected-chromedriver",
            running=False,
        )
        return

    driver = None
    try:
        options = uc.ChromeOptions()
        options.add_argument("--window-size=1400,900")
        options.add_argument("--no-first-run")
        options.add_argument("--no-service-autorun")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.set_capability("goog:loggingPrefs", {"performance": "ALL"})

        driver = uc.Chrome(
            user_data_dir=PROFILE_DIR,
            options=options,
            use_subprocess=True,
        )
        _driver = driver

        driver.get(DED_URL)
        time.sleep(random.uniform(1.5, 2.5))

        if _captura_ok(driver, _scan_logs(driver) or _scan_js_storage(driver)):
            return

        _update("Faça login no DED+ na janela que abriu...")

        deadline = time.time() + TIMEOUT_SEGUNDOS
        while time.time() < deadline:
            time.sleep(2)

            try:
                _ = driver.current_url
            except Exception:
                _update("Janela fechada. Clique em Iniciar para tentar novamente.", running=False)
                _driver = None
                return

            if _captura_ok(driver, _scan_logs(driver) or _scan_js_storage(driver)):
                return

        _update("Tempo esgotado. Tente novamente.", running=False)

    except Exception as e:
        logger.exception("Erro ao iniciar captura")
        _update(f"Erro ao abrir o navegador: {e}", running=False)

    finally:
        if not _state.get("browser_open") and driver is not None:
            try:
                driver.quit()
            except Exception as e:
                logger.debug("Erro ao fechar driver no finally: %s", e)
            _driver = None
