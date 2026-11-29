const selectors = document.querySelectorAll('[data-scene]');
const scenes = document.querySelectorAll('.scene');

for (const button of selectors) {
  button.addEventListener('click', () => {
    for (const scene of scenes) {
      const selected = scene.id === 'scene-' + button.dataset.scene;
      if (!selected) scene.querySelector('video').pause();
      scene.hidden = !selected;
    }
    for (const other of selectors) {
      other.setAttribute('aria-pressed', String(other === button));
    }
  });
}

function showLinkedImplementation() {
  const target = document.getElementById(location.hash.slice(1));
  if (!target) return;

  if (target.hasAttribute('popover') && typeof target.showPopover === 'function') {
    const trigger = document.querySelector('button[popovertarget="' + CSS.escape(target.id) + '"]');
    if (trigger) trigger.scrollIntoView({block: 'center', behavior: 'instant'});
    target.showPopover();
  } else if (target.matches('.kernel-grid article')) {
    target.querySelector('details').open = true;
  }
}

window.addEventListener('hashchange', showLinkedImplementation);
showLinkedImplementation();
