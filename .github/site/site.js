document.documentElement.classList.add('js');
const menu = document.querySelector('#menu');
const search = document.querySelector('#search');
const groups = [...document.querySelectorAll('nav details')];
const links = [...document.querySelectorAll('[data-search]')];

// Old bookmarks point at navigation IDs on the original single-page site.
function legacyLink() {
  let id;
  try {
    id = decodeURIComponent(location.hash.slice(1)).trim();
  } catch {
    return; // A malformed fragment must not disable search or copy controls.
  }
  if (!id) return;
  const target = document.getElementById(id);
  if (target?.matches('nav a[href]')) {
    const destination = new URL(target.href);
    destination.search = location.search;
    location.replace(destination.href);
  } else if (target && id !== location.hash.slice(1)) {
    target.scrollIntoView();
  }
}
legacyLink();
window.addEventListener('hashchange', legacyLink);

menu.onclick = () => {
  menu.setAttribute('aria-expanded', menu.getAttribute('aria-expanded') !== 'true');
};
search.parentElement.hidden = false;
let expanded;
function filter() {
  const query = search.value.trim().toLowerCase().replace(/^oeel\./, '');
  if (query && !expanded) expanded = groups.filter(group => group.open);
  let count = 0;
  for (const link of links) {
    link.hidden = !query.split(/\s+/).every(word => link.dataset.search.toLowerCase().includes(word));
    if (!link.hidden) count++;
  }
  for (const group of groups) {
    const matches = group.querySelectorAll('a:not([hidden])').length;
    group.hidden = !matches;
    group.querySelector('small').textContent = matches;
    if (expanded) group.open = query ? !!matches : expanded.includes(group);
  }
  if (!query) expanded = null;
  document.querySelector('[role=status]').textContent = query && !count ? 'No matching functions.' : '';
}
search.oninput = filter;
window.addEventListener('pageshow', filter);
document.addEventListener('keydown', event => {
  if (event.key === '/' && event.target !== search && !event.metaKey && !event.ctrlKey) {
    event.preventDefault();
    menu.setAttribute('aria-expanded', 'true');
    search.focus();
  } else if (event.key === 'Escape') {
    search.value = '';
    filter();
    menu.setAttribute('aria-expanded', 'false');
    search.blur();
  } else if (event.key === 'Enter' && event.target === search) {
    links.find(link => !link.hidden)?.click();
  }
});
for (const button of document.querySelectorAll('.copy')) {
  const label = button.textContent;
  button.hidden = false;
  button.onclick = async () => {
    const code = button.closest('.snippet').querySelector('code');
    try {
      await navigator.clipboard.writeText(button.dataset.copy || code.textContent);
      button.textContent = 'Copied';
    } catch {
      if (button.dataset.copy) code.textContent = button.dataset.copy;
      window.getSelection().selectAllChildren(code);
      button.textContent = 'Selected — copy manually';
    }
    setTimeout(() => button.textContent = label, 2200);
  };
}
const doi = document.querySelector('#doi');
if (doi) fetch(doi.href, {headers: {Accept: 'text/x-bibliography; style=apa'}})
  .then(async response => {
    if (response.ok) doi.parentElement.after(document.createTextNode(await response.text()));
  }).catch(() => {});
if (location.hostname === 'www.open-geocomputing.org') {
  const script = document.createElement('script');
  script.src = 'https://www.googletagmanager.com/gtag/js?id=G-LEXG2KSC8Q';
  document.head.append(script);
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  gtag('js', new Date());
  gtag('config', 'G-LEXG2KSC8Q', {anonymize_ip: true});
}
