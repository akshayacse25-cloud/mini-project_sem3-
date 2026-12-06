// EventHall - Main JavaScript

const THEME_KEY = 'eventhall_theme';

function getTheme() {
  return localStorage.getItem(THEME_KEY) || 
    (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
}

function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  localStorage.setItem(THEME_KEY, theme);
}

function icon(name) {
  return '<svg class="icon" aria-hidden="true"><use href="#i-' + name + '"></use></svg>';
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') || 'light';
  applyTheme(current === 'dark' ? 'light' : 'dark');
}

// Hall comparison storage & bar
let compareList = JSON.parse(localStorage.getItem('compareList') || '[]');

function updateCompareBar() {
  const checkedBoxes = Array.from(document.querySelectorAll('.compare-checkbox:checked'));
  compareList = checkedBoxes.map(cb => ({
    id: cb.dataset.hallId,
    name: cb.dataset.hallName
  }));
  localStorage.setItem('compareList', JSON.stringify(compareList));
  
  const bar = document.getElementById('compare-bar');
  const count = document.getElementById('compare-count');
  if (bar) {
    bar.style.display = compareList.length > 0 ? 'flex' : 'none';
    if (count) count.textContent = compareList.length;
  }
  
  document.querySelectorAll('.compare-checkbox').forEach(cb => {
    if (compareList.length >= 2 && !cb.checked) {
      cb.disabled = true;
    } else {
      cb.disabled = false;
    }
  });
}

function goCompare() {
  if (compareList.length < 2) {
    alert('Please select 2 halls to compare.');
    return;
  }
  window.location.href = `/halls/compare/?h1=${compareList[0].id}&h2=${compareList[1].id}`;
}

function clearCompare() {
  compareList = [];
  localStorage.removeItem('compareList');
  document.querySelectorAll('.compare-checkbox').forEach(cb => {
    cb.checked = false;
    cb.disabled = false;
  });
  const bar = document.getElementById('compare-bar');
  if (bar) bar.style.display = 'none';
}

function toggleSaveHall(hallId, btn) {
  fetch(`/halls/${hallId}/save/`, {
    method: 'POST',
    headers: {
      'X-CSRFToken': getCookie('csrftoken'),
      'Content-Type': 'application/json'
    }
  })
  .then(r => {
    if (r.status === 403 || r.redirected || !r.ok) {
      window.location.href = '/accounts/login/?next=' + window.location.pathname;
      return null;
    }
    return r.json();
  })
  .then(data => {
    if (data) {
      const labeled = btn.hasAttribute('data-labeled');
      if (data.saved) {
        btn.classList.add('saved');
        btn.innerHTML = icon('heart') + (labeled ? ' Saved' : '');
      } else {
        btn.classList.remove('saved');
        btn.innerHTML = icon('heart') + (labeled ? ' Shortlist' : '');
      }
    }
  })
  .catch(err => console.error(err));
}

function getCookie(name) {
  let cookieValue = null;
  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i++) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === (name + '=')) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }
  return cookieValue;
}

function initGallery() {
  const thumbs = document.querySelectorAll('.gallery-thumb');
  const main = document.getElementById('gallery-main');
  if (!thumbs.length || !main) return;
  
  thumbs.forEach(thumb => {
    thumb.addEventListener('click', () => {
      const nested = thumb.querySelector && thumb.querySelector('img');
      main.src = thumb.dataset.full || (nested ? nested.src : thumb.src);
      thumbs.forEach(t => t.classList.remove('active'));
      thumb.classList.add('active');
    });
  });
}

function animateScores() {
  document.querySelectorAll('.rec-score-fill[data-score]').forEach(el => {
    const score = el.dataset.score;
    setTimeout(() => {
      el.style.width = score + '%';
    }, 150);
  });
}

document.addEventListener('DOMContentLoaded', () => {
  applyTheme(getTheme());
  
  const toggle = document.getElementById('theme-toggle');
  if (toggle) toggle.addEventListener('click', toggleTheme);
  
  // Auto dismiss alerts
  setTimeout(() => {
    document.querySelectorAll('.alert-auto-dismiss').forEach(el => {
      el.style.opacity = '0';
      el.style.transition = 'opacity 0.5s ease';
      setTimeout(() => el.remove(), 500);
    });
  }, 4500);
  
  // Mobile nav toggle
  const mobileToggle = document.getElementById('mobile-nav-toggle');
  const navMenu = document.getElementById('nav-menu');
  if (mobileToggle && navMenu) {
    mobileToggle.addEventListener('click', () => {
      navMenu.classList.toggle('open');
    });
  }
  
  // Modals
  document.querySelectorAll('[data-modal-open]').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetId = btn.dataset.modalOpen;
      const modal = document.getElementById(targetId);
      if (modal) modal.classList.add('active');
    });
  });
  
  document.querySelectorAll('[data-modal-close], .modal-backdrop').forEach(el => {
    el.addEventListener('click', (e) => {
      if (e.target === el || el.hasAttribute('data-modal-close')) {
        document.querySelectorAll('.modal-backdrop.active').forEach(m => m.classList.remove('active'));
      }
    });
  });
  
  // Compare checkboxes
  document.querySelectorAll('.compare-checkbox').forEach(cb => {
    cb.addEventListener('change', updateCompareBar);
  });
  
  // Restore compare state
  if (compareList.length > 0) {
    compareList.forEach(item => {
      const cb = document.querySelector(`.compare-checkbox[data-hall-id="${item.id}"]`);
      if (cb) cb.checked = true;
    });
    updateCompareBar();
  }
  
  initGallery();
  animateScores();
});

