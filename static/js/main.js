(function () {
  const root = document.documentElement;
  const key = 'platevision-theme';
  const saved = localStorage.getItem(key);
  if (saved) root.setAttribute('data-theme', saved);
  document.getElementById('themeToggle')?.addEventListener('click', function () {
    const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    localStorage.setItem(key, next);
  });
})();
