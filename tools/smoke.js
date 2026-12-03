const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1600, height: 950 } });
  const errs = [];
  p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  p.on('pageerror', e => errs.push('pageerror: ' + e.message));
  await p.goto('file:///home/user/univ-map/index.html');
  await p.waitForTimeout(1500);
  const codes = await p.$$eval('.uitem', els => els.map(e => e.dataset.code));
  for (const c of codes) {
    await p.click(`.uitem[data-code="${c}"]`);
    const r = {};
    for (const t of ['overview','general','rec','src']) {
      await p.click(`.tab[data-tab="${t}"]`);
      r[t] = await p.$$eval('.dbody details.exam, .dbody .card, .dbody .fac-block, .dbody table tr', e => e.length);
    }
    const name = await p.textContent('.dhead h2');
    const unk = await p.$$eval('.dbody', e => (e[0].innerText.match(/undefined|NaN|null/g)||[]).length);
    console.log(c, name, JSON.stringify(r), unk ? 'BAD:'+unk : '');
  }
  console.log(errs.join('\n') || 'no errors');
  await b.close();
})();
