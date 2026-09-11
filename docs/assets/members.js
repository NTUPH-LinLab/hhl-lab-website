let members = [];

const grid = document.querySelector('#member-grid');
const photoRoot = 'assets/members/';
const dialog = document.querySelector('#member-dialog');
const categoryLabels = {
  research: 'Research staff',
  master: 'Master student',
  doctoral: 'Doctoral student',
  former: 'Former member'
};

const escapeHtml = value => String(value).replace(/[&<>'"]/g, character => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;'
})[character]);

function openMember(member) {
  if (!dialog) return;
  const image = dialog.querySelector('img');
  image.src = `${photoRoot}${member.photo}`;
  image.alt = member.name;
  dialog.querySelector('#member-dialog-title').textContent = member.name;
  dialog.querySelector('.dialog-meta').textContent = member.meta || categoryLabels[member.category];

  const paragraphs = member.detail.split(/\n\s*\n/).filter(Boolean).map(text => {
    const paragraph = document.createElement('p');
    paragraph.textContent = text.trim();
    return paragraph;
  });
  dialog.querySelector('.dialog-description').replaceChildren(...paragraphs);

  const links = dialog.querySelector('.dialog-links');
  links.replaceChildren(...member.links.map(record => {
    const anchor = document.createElement('a');
    anchor.href = record.href;
    anchor.target = '_blank';
    anchor.rel = 'noopener noreferrer';
    anchor.textContent = record.text || 'View thesis';
    return anchor;
  }));
  links.hidden = member.links.length === 0;
  dialog.showModal();
}

function renderMembers(filter = 'all') {
  const visible = members.filter(member => filter === 'all' || member.category === filter);
  grid.innerHTML = visible.map(member => {
    const index = members.indexOf(member);
    const name = escapeHtml(member.name);
    const meta = escapeHtml(member.meta || categoryLabels[member.category]);
    return `
      <article class="member-card" data-category="${member.category}">
        <div class="member-photo"><img src="${photoRoot}${member.photo}" alt="${name}" loading="lazy"></div>
        <h2>${name}</h2>
        <p>${meta}</p>
        <button type="button" class="member-info" data-member-index="${index}">See Info <span aria-hidden="true">→</span></button>
      </article>`;
  }).join('');

  grid.querySelectorAll('.member-info').forEach(button => button.addEventListener('click', () => {
    const member = members[Number(button.dataset.memberIndex)];
    if (member) openMember(member);
  }));
}

function updateCounts() {
  document.querySelectorAll('[data-member-filter]').forEach(button => {
    const category = button.dataset.memberFilter;
    const count = category === 'all' ? members.length : members.filter(member => member.category === category).length;
    const output = button.querySelector('span');
    if (output) output.textContent = count;
  });
}

document.querySelectorAll('[data-member-filter]').forEach(button => button.addEventListener('click', () => {
  document.querySelectorAll('[data-member-filter]').forEach(item => item.classList.toggle('active', item === button));
  renderMembers(button.dataset.memberFilter);
}));

dialog?.querySelector('.dialog-close').addEventListener('click', () => dialog.close());
dialog?.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });

fetch('assets/member-info.json')
  .then(response => {
    if (!response.ok) throw new Error(`Member data request failed: ${response.status}`);
    return response.json();
  })
  .then(records => {
    members = records;
    updateCounts();
    renderMembers();
  })
  .catch(() => {
    grid.innerHTML = '<p class="member-load-error">Member information is temporarily unavailable.</p>';
  });
