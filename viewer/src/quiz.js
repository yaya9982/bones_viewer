// "Find the bone": asks for a visible structure, checks clicks, keeps a score in localStorage only.
const KEY = 'bv.quiz';

export class Quiz {
  constructor({ pool, structures, ui, onCorrect, onReveal, onEnd }) {
    Object.assign(this, { pool, structures, ui, onCorrect, onReveal, onEnd });
    this.active = false; this.target = null; this.tries = 0; this.recent = [];
    this.stats = load();
  }

  start() {
    this.active = true; this.ui.root.hidden = false; this.session = { done: 0, first: 0 };
    this.next();
    return true;
  }

  next(skipped = false) {
    if (!this.active) return;
    const p = this.pool();
    if (p.length < 2) { this.target = null; this.ui.target.textContent = '—'; this.say('Show at least two bones to continue.', 'bad'); return; }
    if (skipped && this.target) this.session.done++;
    if (skipped && this.target) this.say(`Skipped: that was the ${this.structures[this.target].label.toLowerCase()}.`);
    else this.say('');
    const fresh = p.filter(id => !this.recent.includes(id));
    const from = fresh.length ? fresh : p;
    this.target = from[Math.floor(Math.random() * from.length)];
    this.recent = [this.target, ...this.recent].slice(0, Math.min(20, Math.floor(p.length / 2)));
    this.tries = 0; this.locked = false;
    this.stats.asked++; save(this.stats);
    this.ui.target.textContent = this.structures[this.target].label;
    this.renderScore();
  }

  answer(id) {
    if (!this.active || !this.target || this.locked) return;
    if (id === this.target) {
      this.locked = true;
      this.session.done++;
      if (this.tries === 0) { this.session.first++; this.stats.firstTry++; this.stats.streak++; this.stats.best = Math.max(this.stats.best, this.stats.streak); }
      save(this.stats);
      this.onCorrect(id);
      this.say(`Correct: ${this.structures[id].label}.`, 'ok');
      const t = this.target;
      setTimeout(() => { if (this.active && this.target === t) this.next(); }, 1100);
    } else {
      this.tries++; this.stats.streak = 0; save(this.stats);
      this.say(`That is the ${this.structures[id].label.toLowerCase()}. Try again.`, 'bad');
    }
    this.renderScore();
  }

  reveal() {
    if (!this.target) return;
    this.tries++; this.stats.streak = 0; save(this.stats);
    this.onReveal(this.target);
    this.say(`Here it is. Click it to continue, or skip.`);
    this.renderScore();
  }

  end() {
    this.active = false; this.target = null; this.ui.root.hidden = true; this.onEnd();
  }

  say(text, cls = '') { this.ui.feedback.textContent = text; this.ui.feedback.className = 'quiz-feedback ' + cls; }
  renderScore() {
    const s = this.session || { done: 0, first: 0 };
    this.ui.score.textContent = `${s.first} of ${s.done} right first time · best streak ${this.stats.best}`;
  }
}

function load() {
  try { return { asked: 0, firstTry: 0, streak: 0, best: 0, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; }
  catch { return { asked: 0, firstTry: 0, streak: 0, best: 0 }; }
}
function save(s) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* private mode */ } }
