// The two leaves have matching dimensions. CSS supplies their different pivots.
document.querySelectorAll('.door-pivot-demo').forEach((figure) => {
  const reading = figure.querySelector('.pivot-reading');
  const pair = figure.querySelector('.pivot-pair');
  if (!reading || !pair) return;

  const slider = document.createElement('input');
  slider.type = 'range';
  slider.min = '0';
  slider.max = '90';
  slider.value = '45';
  const control = document.createElement('label');
  control.className = 'pivot-control';
  control.append('开门角度', slider);

  function update() {
    const degrees = slider.valueAsNumber;
    figure.style.setProperty('--pivot-angle', degrees + 'deg');
    slider.setAttribute('aria-valuetext', degrees + ' 度');
    reading.textContent = degrees === 0
      ? '关门 0° 时，两块门板都沿柜体前缘摆放，小方块与固定铰链重合。'
      : '开门 ' + degrees + '° 时，左图的小方块仍在铰链里；右图的小方块已经离开铰链，转进柜内。';
  }

  slider.addEventListener('input', update);
  figure.insertBefore(control, pair);
  update();
});
