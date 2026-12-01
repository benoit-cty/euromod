// TEMPORARY (crash repro) — delete.
const log = (m) => fetch('http://127.0.0.1:5999/log?' + encodeURIComponent(m)).catch(() => {});
window.addEventListener('error', (e) => log('ERROR ' + e.message + ' @' + e.filename + ':' + e.lineno));
window.addEventListener('unhandledrejection', (e) => log('REJECT ' + (e.reason?.stack || e.reason)));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const tab = (name) =>
  [...document.querySelectorAll('[role=tab], .tab')].find((t) => t.textContent.includes(name))?.click();
(async () => {
  log('start');
  await sleep(6000);
  const names = [...document.querySelectorAll('.country strong')].map((s) => s.textContent);
  log('countries ' + names.join(','));
  for (const name of names) {
    for (let k = 0; k < 3; k++) {
      tab('Overview');
      await sleep(500);
      const card = [...document.querySelectorAll('.country')].find(
        (c) => c.querySelector('strong')?.textContent === name,
      );
      if (!card) {
        log('no card ' + name);
        break;
      }
      if (!card.querySelector('.library')) card.querySelector('button.expand')?.click();
      for (let i = 0; i < 40 && !card.querySelector('.list, .library p'); i++) await sleep(500);
      // the largest text by article count, then two others
      const rows = [...card.querySelectorAll('.list tbody tr')];
      const btns = rows
        .map((r) => [r.querySelector('button.title-link'), Number(r.children[4]?.textContent.replace(/\D/g, '') || 0)])
        .filter(([b]) => b);
      btns.sort((a, b) => b[1] - a[1]);
      const pick = [btns[0], btns[Math.floor(btns.length / 2)], btns[btns.length - 1]][k];
      if (!pick) {
        log(name + ' no title buttons');
        break;
      }
      log(`${name} open ${pick[0].textContent.trim().slice(0, 60)} (${pick[1]} art)`);
      pick[0].click();
      for (let i = 0; i < 40 && !document.querySelector('.reader .outline, .reader .callout'); i++) await sleep(500);
      const err = document.querySelector('.reader .callout');
      if (err) log('reader error: ' + err.textContent);
      const units = [...document.querySelectorAll('.reader button.unit')];
      log(`  ${units.length} units listed`);
      for (const u of units.slice(0, 4)) {
        u.click();
        for (let i = 0; i < 20 && !document.querySelector('.reader .article h3, .reader .article .callout'); i++)
          await sleep(300);
        await sleep(300);
        const e2 = document.querySelector('.reader .article .callout');
        log(
          `  article ${u.textContent.trim().slice(0, 30)}: ${e2 ? 'ERR ' + e2.textContent : document.querySelectorAll('.reader .version').length + ' versions'}`,
        );
      }
      document.querySelector('.reader .head button')?.click();
      await sleep(300);
    }
  }
  log('done');
})();
