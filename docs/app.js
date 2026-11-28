'use strict';
const sourceURL = new URL('source.json', location.href).href;
document.querySelector('#source-url').textContent = sourceURL;
document.querySelector('#add-source').href = 'altstore://source?url=' + encodeURIComponent(sourceURL);
document.querySelector('#copy-source').addEventListener('click', async event => {
  const button = event.currentTarget;
  try {
    await navigator.clipboard.writeText(sourceURL);
    button.textContent = 'Copied!';
    document.querySelector('#copy-status').textContent = 'Source URL copied to clipboard.';
  } catch {
    document.querySelector('#copy-status').textContent = 'Copy the source URL shown below the buttons.';
    const selection = getSelection();
    const range = document.createRange();
    range.selectNodeContents(document.querySelector('#source-url'));
    selection.removeAllRanges(); selection.addRange(range);
  }
});
const element = (tag, className, text) => {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text) node.textContent = text;
  return node;
};
const safeURL = url => {
  const parsed = new URL(url, location.href);
  if (parsed.protocol !== 'https:' && parsed.origin !== location.origin) throw new Error('Invalid resource URL');
  return parsed.href;
};
fetch('source.json', {cache:'no-cache'}).then(response => {
  if (!response.ok) throw new Error('Source is unavailable');
  return response.json();
}).then(source => {
  const target = document.querySelector('#apps');
  document.querySelector('#app-count').textContent = source.apps.length + (source.apps.length === 1 ? ' app' : ' apps');
  for (const app of source.apps) {
    const version = app.versions[0];
    const card = element('article', 'app-card');
    const main = element('div', 'app-main');
    const heading = element('div', 'app-heading');
    const icon = element('img', 'app-icon'); icon.src = safeURL(app.iconURL); icon.alt = ''; icon.width=72; icon.height=72;
    const title = element('div'); title.append(element('h3', '', app.name), element('p', 'author', 'By ' + app.developerName));
    heading.append(icon, title);
    const tags = element('div', 'tags');
    for (const label of ['v' + version.version, 'iOS ' + version.minOSVersion + '+', (version.size / 1e6).toFixed(1) + ' MB']) tags.append(element('span', 'tag', label));
    const links = element('div', 'app-links');
    const download = element('a', 'button primary', 'Download IPA'); download.href = safeURL(version.downloadURL);
    const release = element('a', '', 'Release details'); release.href = safeURL(version.downloadURL.split('/download/')[0] + '/tag/' + version.downloadURL.split('/download/')[1].split('/')[0]);
    const upstream = element('a', '', 'Original project'); upstream.href = 'https://github.com/burakgon/OpenScreens';
    links.append(download, release);
    if (app.bundleIdentifier === 'com.burakgon.openscreens') links.append(upstream);
    main.append(heading, element('p', 'app-subtitle', app.subtitle), element('p', 'app-description', app.localizedDescription), tags, links);
    card.append(main);
    const screenshot = Array.isArray(app.screenshots) ? app.screenshots[0] : null;
    if (screenshot) {
      const preview = element('div', 'app-preview');
      const image = element('img'); image.src = safeURL(typeof screenshot === 'string' ? screenshot : screenshot.imageURL); image.alt = app.name + ' app preview'; image.loading = 'lazy';
      preview.append(image); card.append(preview);
    } else { card.style.gridTemplateColumns = '1fr'; }
    target.append(card);
  }
}).catch(() => {
  document.querySelector('#app-count').textContent = 'Source temporarily unavailable';
  const message = element('p', '', 'The app list could not be loaded. You can still open the source feed or GitHub Downloads below.');
  document.querySelector('#apps').append(message);
});
