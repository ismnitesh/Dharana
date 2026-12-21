import { historyAt } from './timeline.mjs';

const slider = document.querySelector('#month');
const buttons = [...document.querySelectorAll('.months button')];

function render(index) {
  const { database, events } = historyAt(index);
  const month = buttons[index].textContent;
  slider.value = index;
  slider.setAttribute('aria-valuetext', month);
  buttons.forEach((button, i) => button.setAttribute('aria-pressed', i === index));
  document.querySelector('#events').replaceChildren(...events.map((text, i) => {
    const entry = document.createElement('li');
    entry.textContent = buttons[i].textContent + ' — ' + text;
    return entry;
  }));
  document.querySelector('output').textContent = database + ' as of ' + month;
}

slider.disabled = false;
slider.oninput = () => render(slider.valueAsNumber);
buttons.forEach((button, i) => button.onclick = () => render(i));
render(slider.valueAsNumber);
