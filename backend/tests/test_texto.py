from app.utils.texto import norm


def test_norm_converte_para_maiusculas():
    assert norm("joão") == "JOAO"


def test_norm_remove_acentos():
    assert norm("Ação") == "ACAO"


def test_norm_substitui_ordinais_por_espaco():
    assert norm("3º EM") == "3 EM"
    assert norm("1ª série") == "1 SERIE"


def test_norm_colapsa_espacos_duplos():
    assert norm("  nome   duplo  ") == "NOME DUPLO"


def test_norm_string_vazia():
    assert norm("") == ""
