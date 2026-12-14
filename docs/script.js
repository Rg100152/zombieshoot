// Mobile menu toggle
const menuBtn = document.getElementById('menuBtn');
const nav = document.getElementById('nav');
if (menuBtn && nav) {
  menuBtn.addEventListener('click', () => nav.classList.toggle('open'));
  nav.querySelectorAll('a').forEach(a => a.addEventListener('click', () => nav.classList.remove('open')));
}

// Copy buttons
document.querySelectorAll('.copy').forEach(btn => {
  btn.addEventListener('click', async () => {
    const text = btn.getAttribute('data-copy') || '';
    try {
      await navigator.clipboard.writeText(text);
      const old = btn.textContent;
      btn.textContent = 'Copied';
      setTimeout(() => { btn.textContent = old; }, 1200);
    } catch (e) {
      btn.textContent = 'Failed';
      setTimeout(() => { btn.textContent = 'Copy'; }, 1200);
    }
  });
});

// Hero terminal animation
const heroAnim = document.getElementById('heroAnim');
const frames = [
`HP 100/100  Ammo 10/10  Score 0  Lvl 1
##########
#........#
#..####..#
#..#z.#..#
#..#X.#..#   ▲
#..####..#
#........#
##########`,
`HP 100/100  Ammo 9/10  Score 10  Lvl 1
##########
#........#
#..####..#
#..#  #..#   ▲
#..#X.#..#   *
#..####..#
#....z...#
##########`,
`HP 95/100  Ammo 8/10  Score 30  Lvl 2
##########
#........#
#..####..#
#..#  #..#
#..#X.#..#   ▲
#..####..#
#........#
##########`,
`HP 95/100  Ammo 10/10  Score 30  Lvl 2
##########
#..z.....#
#..####..#
#..#  #..#
#..#X.#..#   ▲
#..####..#
#........#
##########`
];
if (heroAnim) {
  let i = 0;
  heroAnim.textContent = frames[0];
  setInterval(() => {
    i = (i + 1) % frames.length;
    heroAnim.textContent = frames[i];
  }, 1400);
}
