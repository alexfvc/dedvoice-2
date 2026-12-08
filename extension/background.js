const BACKEND = 'http://localhost:8000/token';

chrome.webRequest.onBeforeSendHeaders.addListener(
  (details) => {
    const auth = details.requestHeaders?.find(
      (h) => h.name.toLowerCase() === 'authorization'
    );
    if (!auth?.value?.toLowerCase().startsWith('bearer ')) return;

    fetch(BACKEND, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ token: auth.value }),
    })
      .then(() => {
        chrome.action.setBadgeText({ text: 'OK' });
        chrome.action.setBadgeBackgroundColor({ color: '#16a34a' });
      })
      .catch(() => {
        chrome.action.setBadgeText({ text: '!' });
        chrome.action.setBadgeBackgroundColor({ color: '#dc2626' });
      });
  },
  { urls: ['https://dedmais.educacao.mg.gov.br/*'] },
  ['requestHeaders', 'extraHeaders']
);
