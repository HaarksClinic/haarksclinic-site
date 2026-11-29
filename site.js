/* ─── NAV SCROLL ─── */
const nav = document.getElementById('nav');
const onScroll = () => nav.classList.toggle('scrolled', window.scrollY > 20);
window.addEventListener('scroll', onScroll, { passive: true });

/* ─── FADE-UP OBSERVER ─── */
const obs = new IntersectionObserver(entries => {
  entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add('visible'); obs.unobserve(e.target); } });
}, { rootMargin: '-60px' });
document.querySelectorAll('.fade-up').forEach(el => obs.observe(el));
setTimeout(() => document.querySelectorAll('.hero .fade-up').forEach(el => el.classList.add('visible')), 80);

/* ─── DISCOVERY TICKER ─── */
const items = [
  'Discovering Orthopaedic Protocols',
  'Indexing Conference Presentations',
  'Connecting Research Papers',
  'Organising Surgical Notes',
  'Finding Clinical Workflows',
  'Linking Voice Learnings'
];
let di = 0;
const dText = document.getElementById('discovery-text');
const dWrap = document.getElementById('discovery');
if (dText && dWrap) setInterval(() => {
  dWrap.style.opacity = 0; dWrap.style.transform = 'translateY(-16px)';
  setTimeout(() => {
    di = (di + 1) % items.length;
    dText.textContent = items[di];
    dWrap.style.transform = 'translateY(16px)';
    requestAnimationFrame(() => { dWrap.style.opacity = 1; dWrap.style.transform = 'translateY(0)'; });
  }, 400);
}, 2800);

/* ─── SPECIALTIES ─── */
/* Specialty cards are now static HTML in #specGrid for crawlability; no JS injection needed. */

/* ─── FAQ TOGGLE ─── */
function toggleFaq(btn) {
  const item = btn.closest('.faq-item');
  const isOpen = item.classList.contains('faq-open');
  document.querySelectorAll('.faq-wrap .faq-item.faq-open').forEach(i => { i.classList.remove('faq-open'); i.querySelector('.faq-q').setAttribute('aria-expanded', 'false'); });
  if (!isOpen) { item.classList.add('faq-open'); btn.setAttribute('aria-expanded', 'true'); }
}

/* ─── PRICING ─── */
let billing = 'monthly';

function setBilling(mode) {
  billing = mode;
  document.getElementById('hpMonthly').setAttribute('aria-pressed', mode === 'monthly');
  document.getElementById('hpAnnual').setAttribute('aria-pressed', mode === 'annual');
  document.querySelectorAll('#pricing [data-monthly]').forEach(el => { el.textContent = el.dataset[mode]; });
}

(function () {
  const track = document.getElementById('hpTrack');
  if (!track) return;
  const cards = track.querySelectorAll('.hp-card');
  const dots = document.querySelectorAll('#hpDots .hp-dot');
  dots.forEach((d, i) => d.addEventListener('click', () => {
    track.scrollTo({ left: cards[i].offsetLeft - (track.clientWidth - cards[i].offsetWidth) / 2, behavior: 'smooth' });
  }));
  track.addEventListener('scroll', () => {
    const mid = track.scrollLeft + track.clientWidth / 2;
    let idx = 0, best = Infinity;
    cards.forEach((c, i) => { const dist = Math.abs(c.offsetLeft + c.offsetWidth / 2 - mid); if (dist < best) { best = dist; idx = i; } });
    dots.forEach((d, i) => d.setAttribute('aria-current', i === idx));
  }, { passive: true });
})();


/* ─── PLAN DETAIL ─── */
const planDetails = {
  founding: {
    eyebrow: 'First 50',
    name: 'Founding Surgeon',
    price: '$299',
    period: '/yr',
    tagline: 'A founding membership for surgeons who join in the first 50. Complete platform access at $299/year, fixed for 3 years.',
    included: [
      { title: 'Complete platform access', body: 'Every feature available on Haarks Clinic, including capabilities introduced in future releases within this tier.' },
      { title: 'Founding Surgeon badge', body: 'A recognised identifier within the app that marks your status as a founding member.' },
      { title: 'Price fixed for 3 years', body: 'The $299 annual rate is fixed for your 3-year founding term. Future price changes do not apply during this period.' },
      { title: 'Direct founder channel', body: 'A private line of communication with the founding team for feedback, questions, and early input on product direction.' },
      { title: 'Priority support, always', body: 'Your queries and issues are addressed with priority support.' },
      { title: 'Access to GEAR', body: 'A place to buy surgical equipment, with special discounts for Haarks subscribers.' }
    ],
    howItWorks: 'As a Founding Surgeon, you have access to the complete Haarks Clinic environment from day one, the personal AI, Knowledge Vault, voice case logging, and all current features. You can organise and retrieve your professional knowledge, run AI queries against your own case library and connected information, and log cases by voice. Your founding status is visible within the app and opens a direct communication line with the founding team.',
    bestFor: 'Surgeons who want to establish a personal knowledge practice from the earliest stage and are committed to building a long-term AI-assisted knowledge layer. This tier is designed for those who value both platform depth and direct engagement with the product team during its formative period.',
    whatToExpect: 'Founding Surgeon access is annual only and non-refundable. Founding subscribers are invited to engage actively, sharing feedback and helping shape the product\'s early direction. In return, the founding price is fixed for the 3-year founding term and the complete platform is accessible from the first day of your subscription.',
    note: 'Haarks Clinic is designed to help surgeons organise, search, and retrieve their own professional knowledge and connected information. It supports information discovery and professional workflows. It does not replace the independent clinical judgment of the treating surgeon.'
  },
};

const pdCheck = '<svg class="pdetail-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>';

function openPlanDetail(planId) {
  const p = planDetails[planId];
  if (!p) return;
  const isFounding = planId === 'founding';
  const priceStr = isFounding ? p.price : (billing === 'annual' ? p.price.annual : p.price.monthly);
  const periodStr = isFounding ? p.period : (billing === 'annual' ? p.period.annual : p.period.monthly);
  const includedHtml = p.included.map(item =>
    '<li class="pdetail-include-item">' + pdCheck +
    '<div><strong class="pdetail-include-title">' + item.title + '</strong>' +
    '<p class="pdetail-include-body">' + item.body + '</p></div></li>'
  ).join('');
  document.getElementById('pdetail-content').innerHTML =
    '<div class="pdetail-head">' +
      (p.eyebrow ? '<span class="pdetail-eyebrow">' + p.eyebrow + '</span>' : '') +
      '<div class="pdetail-name" id="pdetail-name">' + p.name + '</div>' +
      '<div class="pdetail-price-row"><span class="pdetail-price">' + priceStr + '</span><span class="pdetail-period">' + periodStr + '</span></div>' +
      '<p class="pdetail-tagline">' + p.tagline + '</p>' +
    '</div>' +
    '<div class="pdetail-sections">' +
      '<div class="pdetail-section">' +
        '<h4 class="pdetail-section-h">What\'s included</h4>' +
        '<ul class="pdetail-include-list">' + includedHtml + '</ul>' +
      '</div>' +
      '<div class="pdetail-section">' +
        '<h4 class="pdetail-section-h">How this works</h4>' +
        '<p class="pdetail-body-text">' + p.howItWorks + '</p>' +
      '</div>' +
      '<div class="pdetail-section">' +
        '<h4 class="pdetail-section-h">Best suited for</h4>' +
        '<p class="pdetail-body-text">' + p.bestFor + '</p>' +
      '</div>' +
      '<div class="pdetail-section">' +
        '<h4 class="pdetail-section-h">What to expect</h4>' +
        '<p class="pdetail-body-text">' + p.whatToExpect + '</p>' +
      '</div>' +
    '</div>' +
    '<div class="pdetail-footer">' +
      '<p class="pdetail-note"><strong>Note:</strong> ' + p.note + '</p>' +
      '<button class="pdetail-dismiss" onclick="closePlanDetail()">Close</button>' +
    '</div>';
  document.getElementById('pdetail-overlay').classList.add('open');
  document.body.style.overflow = 'hidden';
  document.getElementById('pdetail-overlay').scrollTop = 0;
}

function closePlanDetail() {
  document.getElementById('pdetail-overlay').classList.remove('open');
  document.body.style.overflow = '';
}

const pdOverlay = document.getElementById('pdetail-overlay');
if (pdOverlay) pdOverlay.addEventListener('click', function(e) {
  if (e.target.id === 'pdetail-overlay') closePlanDetail();
});

/* Ask Haarks demo: swap illustrative recall examples. All responses are
   illustrative (not real patient data) and show which of your own records
   they draw on. Haarks answers from your documented information only. */
(function(){
  var casesBadge = '<div class="ai-src-badge"><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>Your Cases</div>';
  var vaultBadge = '<div class="ai-src-badge"><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>Your Vault</div>';
  function fb(t){ return '<div class="ai-found-badge"><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>'+t+'</div>'; }
  var DEMO = [
    { q:"What did I document in my previous valgus TKR cases?",
      found:["4 matching cases found","1 protocol in your vault"],
      a:["Based on your 4 documented valgus TKR cases, your notes consistently describe a medial parapatellar approach with a lateral retinacular release when required. Your vault protocol records pie-crusting of the posterolateral capsule as your documented technique for soft-tissue balancing.",
         "In 3 of your 4 logged cases you noted good ligament balance without constrained implants. Your most recent case documented an LCL release for a 16° valgus deformity."],
      src:[casesBadge,vaultBadge] },
    { q:"Show me my protocol for this procedure.",
      found:["1 protocol in your vault","Added by you"],
      a:["Your saved valgus TKR protocol records a medial parapatellar approach, pie-crusting of the posterolateral capsule for soft-tissue balancing, and a lateral retinacular release when required.",
         "This is the document you connected to your vault. Open it to read the full version exactly as you wrote it."],
      src:[vaultBadge] },
    { q:"Which of my documented cases used a cemented implant?",
      found:["3 matching cases found"],
      a:["Three of your logged cases record a cemented implant. Each entry shows the implant you noted, the date, and your own operative notes.",
         "Open any case to see the implant details exactly as you recorded them."],
      src:[casesBadge] },
    { q:"What complications have I documented in similar cases?",
      found:["2 cases with documented notes"],
      a:["Across your documented valgus TKR cases, two entries record complications you noted during follow-up, together with the management you documented at the time.",
         "This reflects only what you recorded. Open each case for your full notes."],
      src:[casesBadge] },
    { q:"Show me the sources behind this answer.",
      found:["4 cases","1 protocol"],
      a:["Every answer lists what it drew on. This response was built from four of your logged cases and one protocol in your vault.",
         "Tap any source to open the original case or document."],
      src:[casesBadge,vaultBadge] }
  ];
  window.askHaarks = function(i){
    var d = DEMO[i]; if(!d) return;
    var q=document.getElementById('demoQ'); if(q) q.textContent=d.q;
    var f=document.getElementById('demoFound'); if(f) f.innerHTML=d.found.map(fb).join('');
    var a=document.getElementById('demoAnswer'); if(a) a.innerHTML=d.a.map(function(p){return '<p>'+p+'</p>';}).join('');
    var s=document.getElementById('demoSources'); if(s) s.innerHTML=d.src.join('');
    var chips=document.querySelectorAll('#askChips .ask-chip');
    chips.forEach(function(c,n){ c.classList.toggle('active', n===i); });
  };
})();

/* Mobile menu: close on nav link tap */
(function(){var t=document.getElementById('navtoggle');if(t){document.querySelectorAll('.nav-center .nav-link').forEach(function(a){a.addEventListener('click',function(){t.checked=false;});});}})();
