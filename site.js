import {
  normalisePuzzle,
  restoreState
} from './core.js';

function datedPuzzles(data) {
  let index = 0;

  return data.puzzles.map(puzzle => {
    const date = puzzle.date || new Date(
      Date.parse(data.startDate + 'T00:00:00Z') +
      index++ * 86400000
    ).toISOString().slice(0, 10);

    return {...puzzle, date};
  });
}
/* Resolve images from the website root, including on dated pages. */
export function assetUrl(path) {
  return new URL(path, location.origin + '/').href;
}

/* Send events through your existing Google Analytics installation. */
export function track(name, parameters = {}) {
  const productionHosts = [
    'cinemandali.org',
    'www.cinemandali.org'
  ];

  if (!productionHosts.includes(location.hostname)) return;

  if (typeof window.gtag === 'function') {
    window.gtag('event', name, parameters);
  }
}

/* Show the daily note and explanations after a finished game. */
export function renderAfterGame(puzzle, state) {
  const box = document.getElementById('puzzleContact');

  if (!box) return;

  box.hidden = state.status === 'playing';

  if (box.hidden) return;

  const message = document.getElementById('dailyPuzzleMessage');

  message.textContent =
    typeof puzzle.dailyMessage === 'string'
      ? puzzle.dailyMessage.trim()
      : '';

  message.hidden = !message.textContent;

  const explanations =
    document.getElementById('categoryExplanations');

  explanations.replaceChildren();

  for (const group of puzzle.groups) {
    const details = document.createElement('details');

    const summary = document.createElement('summary');
    summary.textContent = group.name;

    const cards = document.createElement('p');

    cards.textContent = group.items
      .map(item => item.title)
      .join(' · ');

    details.append(summary, cards);

    if (
      typeof group.explanation === 'string' &&
      group.explanation.trim()
    ) {
      const note = document.createElement('p');
      note.textContent = group.explanation;
      details.append(note);
    }

    explanations.append(details);
  }
}

/* Use the same example in the popup and instructions page. */
function addExample() {
  const keys = document.querySelectorAll(
    '#rulesDialog .difficulty-key, .rules-page .difficulty-key'
  );

  keys.forEach(key => {
    const box = document.createElement('section');
    box.className = 'how-example';

    box.innerHTML = `
      <h3>A sample connection</h3>

      <div class="example-cards">
        <span>Kareena Kapoor</span>
        <span>Karisma Kapoor</span>
        <span>Ranbir Kapoor</span>
        <span>Shahid Kapoor</span>
      </div>

      <p>
        <strong>The connection:</strong>
        Actors with the surname Kapoor.
      </p>
    `;

    key.before(box);
  });
}

/* Add month filtering and restore progress on the archive page. */
async function setupArchive() {
  const list = document.getElementById('publishedArchive');

  if (!list) return;

  const month = document.getElementById('archiveMonth');

  const cards = [
    ...list.querySelectorAll('[data-date]')
  ];

  function filter() {
    for (const card of cards) {
      card.hidden =
        !!month.value &&
        !card.dataset.date.startsWith(month.value);
    }

    const visible = cards.filter(card => !card.hidden).length;

    document.getElementById('archiveCount').textContent =
      visible + ' shows';
  }

  month.addEventListener('change', filter);
  filter();

  try {
    const response = await fetch('/puzzles.json', {
      cache: 'no-store'
    });

    if (!response.ok) {
      throw new Error('Unable to load progress');
    }

    const data = await response.json();

    const byDate = new Map(
      datedPuzzles(data).map(raw => [raw.date, raw])
    );

    /* Explicitly dated puzzles take priority. */
    for (const raw of data.puzzles) {
      if (raw.date) byDate.set(raw.date, raw);
    }

    for (const card of cards) {
      const date = card.dataset.date;
      const raw = byDate.get(date);

      if (!raw) continue;

      let saved = null;

      try {
        const key =
          list.dataset.storagePrefix + date + '.' + raw.id;

        saved = JSON.parse(localStorage.getItem(key));
      } catch (error) {
        if (!(error instanceof SyntaxError)) throw error;
      }

      const state = restoreState(
        normalisePuzzle(raw),
        date,
        false,
        saved
      );

      let status = 'Unplayed · Play →';

      if (state.status === 'won') {
        status = '4/4 · Completed';
      } else if (state.status === 'lost') {
        status = state.solved.length + '/4 · Finished';
      } else if (state.guesses.length) {
        status = 'Continue puzzle →';
      }

      card.querySelector('.archive-status').textContent = status;
    }
  } catch {
    document.getElementById('archiveProgressNote').textContent =
      'Saved progress could not be read. ' +
      'All puzzles are still available below.';
  }
}

function init() {
  addExample();
  setupArchive();

  document.addEventListener('click', event => {
    const link =
      event.target instanceof Element
        ? event.target.closest('a[href]')
        : null;

    if (!link) return;

    const url = new URL(link.href);

    if (url.hostname === 'chat.whatsapp.com') {
      track('whatsapp_click', {
        placement: link.closest('#puzzleContact')
          ? 'after_game'
          : 'page'
      });
    } else if (url.hostname.endsWith('instagram.com')) {
      track('instagram_click');
    } else if (
      url.origin === location.origin &&
      link.closest('#publishedArchive')
    ) {
      track('archive_play_click', {
        puzzle_date: link.dataset.date
      });
    }
  });
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', init, {
    once: true
  });
} else {
  init();
}
