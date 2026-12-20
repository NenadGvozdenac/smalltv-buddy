{
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Without motion, an animation becomes its first frame.
  const freeze = img => {
    if (!still || !img.src.endsWith('.gif')) return;
    const draw = () => {
      if (!img.src.endsWith('.gif')) return;
      const c = document.createElement('canvas');
      c.width = img.naturalWidth;
      c.height = img.naturalHeight;
      c.getContext('2d').drawImage(img, 0, 0);
      img.src = c.toDataURL();
    };
    if (img.complete && img.naturalWidth) draw();
    else img.addEventListener('load', draw, { once: true });
  };
  document.querySelectorAll('img').forEach(freeze);

  const list = document.getElementById('moments');
  const picture = document.getElementById('moment');
  const buttons = [...list.querySelectorAll('button')];
  const show = button => {
    for (const b of buttons) b.setAttribute('aria-pressed', b === button);
    picture.src = `img/${button.dataset.picture}.gif`;
    picture.alt = button.dataset.alt;
    freeze(picture);
  };

  // Walks through the moments while they're on screen, until someone takes over.
  let walking = !still;
  let timer = null;
  const takeOver = () => {
    walking = false;
    clearInterval(timer);
  };
  list.addEventListener('focusin', takeOver);
  list.addEventListener('click', e => {
    const button = e.target.closest('button');
    if (!button) return;
    takeOver();
    show(button);
  });
  new IntersectionObserver(([entry]) => {
    clearInterval(timer);
    if (!entry.isIntersecting || !walking) return;
    timer = setInterval(() => {
      const now = buttons.findIndex(b => b.getAttribute('aria-pressed') === 'true');
      show(buttons[(now + 1) % buttons.length]);
    }, 3200);
  }, { threshold: 0.5 }).observe(picture);

  for (const button of document.querySelectorAll('[data-copy]')) {
    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(document.getElementById(button.dataset.copy).textContent);
        button.textContent = 'Copied';
      } catch {
        button.textContent = 'Select and copy';
      }
      setTimeout(() => { button.textContent = 'Copy'; }, 2000);
    });
  }
}
