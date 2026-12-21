import { snapshot } from './model';

const slider = document.querySelector('#month');
const buttons = [...document.querySelectorAll('.months button')];

function render(index) {
  const cutoff = [0, 2, 3][index];
  const { database, events } = snapshot(cutoff, cutoff);
  const month = buttons[index].textContent;
  slider.value = index;
  slider.setAttribute('aria-valuetext', month);
  buttons.forEach((button, i) => button.setAttribute('aria-pressed', i === index));
  document.querySelector('#events').replaceChildren(...events.map(({date, title}) => {
    const entry = document.createElement('li');
    entry.textContent = date + ' — ' + title;
    return entry;
  }));
  document.querySelector('output').textContent = database + ' as of ' + month;
}

slider.disabled = false;
slider.oninput = () => render(slider.valueAsNumber);
buttons.forEach((button, i) => button.onclick = () => render(i));
render(slider.valueAsNumber);
