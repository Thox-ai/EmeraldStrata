// EmeraldStrata landing page. The page works without this file: it only picks
// the visitor's system, adds Copy buttons, and names the layers of the gem.
'use strict';

if (/Mac/.test(navigator.platform) && !navigator.maxTouchPoints) {
  document.querySelector('input[value=mac]').checked = true;
}

for (const box of document.querySelectorAll('.code')) {
  const pre = box.querySelector('pre');
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = 'Copy';
  button.setAttribute('aria-live', 'polite');
  let timer;
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(pre.textContent);
      button.textContent = 'Copied';
    } catch {
      // No clipboard access: select the text so the visitor can copy it.
      getSelection().selectAllChildren(pre);
      button.textContent = 'Selected';
    }
    clearTimeout(timer);
    timer = setTimeout(() => { button.textContent = 'Copy'; }, 2000);
  });
  box.append(button);
}

const gem = document.getElementById('gem');
const read = document.getElementById('read');
const pick = (layer) => {
  gem.querySelector('.on')?.classList.remove('on');
  gem.classList.toggle('pick', Boolean(layer));
  layer?.classList.add('on');
  read.textContent = layer ? layer.dataset.m : read.dataset.rest;
};
const under = (event) => pick(event.target.closest('[data-m]'));
gem.addEventListener('pointerover', under);
gem.addEventListener('pointerdown', under);
gem.addEventListener('pointerleave', (event) => { if (event.pointerType === 'mouse') pick(null); });
