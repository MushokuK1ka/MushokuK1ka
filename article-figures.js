// Each figure is already a complete, printable walkthrough in the article HTML.
for (const figure of document.querySelectorAll('figure.algorithm-trace')) {
  const list = figure.querySelector(':scope > ol');
  if (!list || list.children.length < 2 || figure.classList.contains('trace-enhanced')) continue;

  const steps = Array.from(list.children);
  const controls = document.createElement('div');
  controls.className = 'trace-controls';
  const count = document.createElement('span');
  count.className = 'trace-count';
  const announcement = document.createElement('span');
  announcement.className = 'sr-only';
  announcement.setAttribute('role', 'status');
  announcement.setAttribute('aria-atomic', 'true');
  let current = 0;

  function button(label, offset) {
    const control = document.createElement('button');
    control.type = 'button';
    control.textContent = label;
    control.addEventListener('click', () => {
      const next = current + offset;
      if (next < 0 || next >= steps.length) return;
      steps[current].classList.remove('trace-current');
      current = next;
      showStep();
      announcement.textContent = count.textContent + '。' + steps[current].querySelector('p').textContent;
    });
    return control;
  }

  const previous = button('上一步', -1);
  const next = button('下一步', 1);
  function showStep() {
    steps[current].classList.add('trace-current');
    count.textContent = '第 ' + (current + 1) + ' / ' + steps.length + ' 步';
    previous.setAttribute('aria-disabled', String(current === 0));
    next.setAttribute('aria-disabled', String(current === steps.length - 1));
  }

  controls.append(previous, count, next, announcement);
  figure.append(controls);
  showStep();
  figure.classList.add('trace-enhanced');
}
