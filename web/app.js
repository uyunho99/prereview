/* 프리뷰 화면. window.PREREVIEW(data.js)를 읽어 그린다.
   mode가 "local"이면 결정을 로컬 서버에 보내 파일로 저장하고,
   "demo"이면 브라우저 안에서만 바꾼다. 상태 형식은 docs/data-contract.md에 있다. */
let S = window.PREREVIEW;
const LOCAL = S.mode === 'local';
const ICON = {
  file: '<path d="M14 3H6v18h12V7z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
  book: '<path d="M5 4h14v16H7a2 2 0 0 1-2-2z"/><path d="M5 18a2 2 0 0 1 2-2h12M9 8h6"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3 2"/>',
  search: '<circle cx="11" cy="11" r="6"/><path d="m20 20-4.5-4.5"/>',
  play: '<path d="M7 5v14l11-7z"/>', down: '<path d="M12 4v11m-4-4 4 4 4-4M5 20h14"/>',
  up: '<path d="m6 15 6-6 6 6"/>', dn: '<path d="m6 9 6 6 6-6"/>', x: '<path d="m6 6 12 12M18 6 6 18"/>'
};
const ui = { sel: {}, tab: {}, open: false, q: '', status: '', busy: false };
let toastTimer;

// 도우미
const $ = s => document.querySelector(s);
const ic = n => `<svg viewBox="0 0 24 24" aria-hidden="true">${ICON[n]}</svg>`;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const chip = (t, c = '') => `<span class="chip ${c}">${t}</span>`;
const pct = (a, b) => b ? Math.round(a / b * 100) + '%' : '없음';
const day = s => { const m = /^\d{4}-(\d\d)-(\d\d)(?:T(\d\d:\d\d))?/.exec(s || ''); return m ? `${+m[1]}월 ${+m[2]}일${m[3] ? ' ' + m[3] : ''}` : ''; };
const link = u => /^https:\/\//.test(u || '') ? esc(u) : '#';
const draftOf = id => S.drafts.find(d => d.id === id);
const critOf = id => S.criteria.find(c => c.id === id);
const checked = d => d.run.status === 'done';
const comments = d => d.items.filter(x => x.kind === 'comment');
const isHit = (d, x) => !!(d.meeting && d.meeting.outcomes[x.id] && d.meeting.outcomes[x.id].hit);
const hits = d => comments(d).filter(x => isHit(d, x)).length;
// 한 문장에 지적이 둘이면 나중에 반영한 문장을 쓴다
const fixedOn = (d, no) => d.items.filter(x => x.line === no && x.decision && x.decision.action === 'fixed').sort((a, b) => (b.decision.at || '').localeCompare(a.decision.at || ''))[0];
const sentence = (d, no) => (d.lines.find(l => l.no === no) || {}).text;
const route = () => { const [p, id] = location.hash.slice(2).split('/'); return { p: p || 'drafts', id }; };
const cur = () => draftOf(route().id);
function toast(t) { $('#toast').textContent = t; clearTimeout(toastTimer); toastTimer = setTimeout(() => $('#toast').textContent = '', 3200); }
function status(d) {
  if (d.run.status === 'approved') return ['실행 대기', 'b'];
  if (d.run.status === 'running') return ['점검 중', 'b'];
  if (!checked(d)) return ['점검 전', ''];
  if (d.meeting) return ['채점 완료', 'g'];
  return d.items.every(x => x.decision) ? ['미팅 대기', 'b'] : ['확인 필요', 'a'];
}
const decision = x => !x.decision ? chip('확인 전', 'a') : x.decision.action === 'fixed' ? chip('고침', 'g') : chip('유지');

// 상태를 바꾸는 일. demo의 규칙은 prereview/store.py와 같다.
const demoActions = {
  approve({ draft }) { draftOf(draft).run.status = 'approved'; },
  decide({ draft, item, action, text }) { draftOf(draft).items.find(x => x.id === item).decision = action ? { action, text } : null; },
  'sample-meeting'({ draft }) { const d = draftOf(draft); d.meeting = d.sample.meeting; },
  outcome({ draft, item, hit }) { const o = draftOf(draft).meeting.outcomes; (o[item] = o[item] || { said: null }).hit = hit; },
  'add-criterion'({ draft, missed }) {
    const m = draftOf(draft).meeting.missed.find(x => x.id === missed); m.added = true;
    const n = Math.max(0, ...S.criteria.map(c => +c.id.slice(1) || 0)) + 1;
    S.criteria.push({ id: 'c' + n, text: m.criterion, scope: 'lab', people: 1, status: 'pending' });
  },
  'confirm-criterion'({ criterion, scope }) { Object.assign(critOf(criterion), { status: 'active', scope }); },
  'reject-criterion'({ criterion }) {
    const { text } = critOf(criterion);
    S.criteria = S.criteria.filter(c => c.id !== criterion);
    S.drafts.forEach(d => d.meeting && d.meeting.missed.forEach(m => { if (m.criterion === text) m.added = false; }));
  }
};
async function send(action, body, done) {
  if (ui.busy) return;
  if (!LOCAL) { demoActions[action](body); draw(); if (done) toast(done); return; }
  ui.busy = true;
  try {
    const r = await fetch('/api/' + action, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    const j = await r.json();
    if (!r.ok) throw new Error(j.error);
    S = j; draw(); if (done) toast(done);
  } catch (e) { toast(e instanceof TypeError ? '저장하지 못했습니다. 로컬 서버가 켜져 있는지 확인해 주세요.' : e.message); }
  finally { ui.busy = false; }
}
/* 에이전트가 파일을 고치는 동안 화면이 따라간다. 문장을 고쳐 쓰는 중에는 건드리지 않는다. */
async function poll() {
  if (ui.busy || !S.drafts.some(d => ['approved', 'running'].includes(d.run.status))) return;
  try {
    const next = await (await fetch('/api/state')).json();
    if (ui.busy || JSON.stringify(next) === JSON.stringify(S) || document.activeElement.id === 'fix') return;
    const before = S.drafts.filter(checked).length;
    S = next; draw();
    if (S.drafts.filter(checked).length > before) toast('점검이 끝났습니다.');
  } catch { /* 서버가 잠시 꺼져도 다음 차례에 다시 묻는다 */ }
}
function simulate(d) {
  const go = i => {
    d.run.steps.forEach((s, k) => s.status = k < i ? 'done' : k === i ? 'running' : 'waiting');
    if (i === d.run.steps.length) {
      Object.assign(d.run, { status: 'done', finished_at: '2026-12-30T15:00' });
      d.items = d.sample.items; draw(); return toast('점검이 끝났습니다.');
    }
    d.run.status = 'running'; draw(); setTimeout(go, 650, i + 1);
  };
  go(0);
}

// 화면
function nav(p) {
  const runs = S.drafts.filter(d => d.run.status !== 'waiting').length;
  $('#nav').innerHTML = [['drafts', '초안', 'file', S.drafts.length], ['criteria', '기준집', 'book', S.criteria.length], ['runs', '실행 기록', 'clock', runs]]
    .map(([k, t, i, n]) => `<a href="#/${k}" ${p === k || (p === 'draft' && k === 'drafts') ? 'aria-current="page"' : ''}>${ic(i)}${t}<b>${n}</b></a>`).join('');
  $('#where').innerHTML = LOCAL
    ? `<strong>${esc(S.workspace)}</strong>${S.fictional ? '가상 자료입니다. ' : ''}결정한 내용은 작업 폴더에 저장됩니다.`
    : '<strong>시연용 화면</strong>초안과 미팅은 가상이고, 지적은 미리 써 둔 예시입니다. AI는 연결되어 있지 않습니다.';
}
const kpi = cells => `<div class="kpi">${cells.map(([a, b, c]) => `<div><span>${a}</span><b>${b}</b><span>${c}</span></div>`).join('')}</div>`;

function vDrafts() {
  const rows = S.drafts.filter(d => d.title.includes(ui.q) && (!ui.status || status(d)[0] === ui.status))
    .sort((a, b) => (b.updated || '').localeCompare(a.updated || ''));
  const ok = S.drafts.filter(checked), met = S.drafts.filter(d => d.meeting && checked(d));
  const sum = (list, f) => list.reduce((a, d) => a + f(d), 0);
  const f = sum(met, d => comments(d).length), h = sum(met, hits), got = h + sum(met, d => d.meeting.missed.length);
  return `<div class="head"><div class="title"><h1>초안</h1></div><p class="desc">랩미팅 전에 초안을 점검하고, 미팅이 끝나면 예보가 맞았는지 채점합니다.</p></div>
  <div class="pad" style="padding-bottom:0">${kpi([['확인할 지적', sum(ok, d => d.items.filter(x => !x.decision).length), `점검한 초안 ${ok.length}개`],
    ['점검 전 초안', S.drafts.length - ok.length, `전체 ${S.drafts.length}개`], ['적중률', pct(h, f), `예보 ${f}개 중 ${h}개`], ['포착률', pct(h, got), `받은 지적 ${got}개 중 ${h}개`]])}</div>
  <div class="tools" style="padding-top:0"><div class="search">${ic('search')}<input id="q" data-k="q" type="search" placeholder="제목 검색" aria-label="제목 검색" value="${esc(ui.q)}"></div>
  <select id="fil" data-k="fil" aria-label="상태"><option value="">모든 상태</option>${['점검 전', '실행 대기', '점검 중', '확인 필요', '미팅 대기', '채점 완료'].map(s => `<option ${ui.status === s ? 'selected' : ''}>${s}</option>`).join('')}</select></div>
  <div class="pad"><div class="box">${rows.length ? `<table><thead><tr><th>제목</th><th>상태</th><th class="num md">예상 지적</th><th class="num md">처리</th><th class="num md">적중률</th><th class="md">수정일</th></tr></thead><tbody>${rows.map(d => `
    <tr data-do="go" data-a="draft/${d.id}"><td><button class="rowbtn" data-k="d-${d.id}">${esc(d.title)}</button></td><td>${chip(...status(d))}</td>
    <td class="num md">${checked(d) ? comments(d).length + '개' : ''}</td><td class="num md">${checked(d) ? `${d.items.filter(x => x.decision).length} / ${d.items.length}` : ''}</td>
    <td class="num md">${d.meeting && checked(d) ? pct(hits(d), comments(d).length) : ''}</td><td class="md mute nw">${day(d.updated)}</td></tr>`).join('')}</tbody></table>`
    : `<div class="empty"><h2>${S.drafts.length ? '맞는 초안이 없습니다' : '아직 초안이 없습니다'}</h2><p class="mute">${S.drafts.length ? '검색어나 상태를 바꿔 보세요.' : '작업 폴더의 drafts에 draft.md를 넣어 주세요.'}</p></div>`}</div></div>`;
}

function vDraft(d) {
  const t = ui.tab[d.id] || 'check';
  return `<div class="head"><p class="crumb"><a href="#/drafts">초안</a>${d.updated ? ` / ${day(d.updated)} 수정` : ''}</p>
  <div class="title"><h1>${esc(d.title)}</h1>${chip(...status(d))}<div class="end">${checked(d) ? `<button class="btn" data-k="dl" data-do="save">${ic('down')}수정본 내려받기</button>` : ''}</div></div>
  <div class="tabs" role="tablist">${[['check', '점검 결과'], ['meet', '미팅 채점']].map(([k, n]) => `<button role="tab" aria-selected="${t === k}" data-k="t-${k}" data-do="tab" data-a="${k}">${n}</button>`).join('')}</div></div>
  ${t === 'check' ? (checked(d) ? vCheck(d) : vPlan(d)) : vMeet(d)}`;
}

function vPlan(d) {
  const st = d.run.status, cmd = `/prereview ${d.id}`;
  return `<div class="pad"><div class="plan"><h2 class="h">점검 계획</h2><div class="box"><table><thead><tr><th></th><th>단계</th><th>맡는 곳</th><th>상태</th></tr></thead><tbody>${d.run.steps.map((s, i) => `
    <tr><td>${i + 1}</td><td>${esc(s.name)}</td><td class="mute">${esc(s.by)}</td><td class="nw">${s.status === 'done' ? chip('완료', 'g') : s.status === 'running' ? '<span class="spin" role="img" aria-label="실행 중"></span>' : '<span class="mute">대기</span>'}</td></tr>`).join('')}</tbody></table></div>
  ${st === 'waiting' ? `<div class="acts"><button class="btn pri" data-k="run" data-do="approve">${LOCAL ? '계획 승인' : ic('play') + '계획 승인하고 실행'}</button></div>`
    : LOCAL && st === 'approved' ? `<div class="note"><p>계획을 승인했습니다. 저장소 폴더에서 Claude Code를 열고 아래 명령을 입력하면 점검을 시작합니다.</p><div class="cmd"><code>${cmd}</code><button class="btn" data-k="cp" data-do="copy" data-a="${cmd}">복사</button></div></div>`
    : '<p class="note mute">점검하는 중입니다. 끝나면 결과가 이 화면에 나옵니다.</p>'}
  <h2 class="h">초안</h2><div class="box"><div style="padding:8px 0">${lines(d, true)}</div></div></div></div>`;
}

function lines(d, plain) {
  return d.lines.map(l => {
    if (l.type === 'heading') return `<p class="sec">${esc(l.text)}</p>`;
    const same = d.items.filter(x => x.line === l.no), x = fixedOn(d, l.no) || same[0], k = d.items.indexOf(x);
    if (plain || !x) return `<div class="ln"><span>${l.no}</span><span>${esc(l.text)}</span></div>`;
    const a = x.decision && x.decision.action, on = d.items[ui.sel[d.id]] && d.items[ui.sel[d.id]].line === l.no;
    const body = a === 'fixed' ? `<del>${esc(l.text)}</del> <ins>${esc(x.decision.text)}</ins>` : `<span class="hl ${a === 'kept' ? 'k' : x.kind === 'number' ? 'r' : ''}">${esc(l.text)}</span>`;
    return `<button class="ln ${on ? 'on' : ''}" data-k="l-${k}" data-do="pick" data-a="${k}" aria-pressed="${on}"><span>${l.no}</span><span>${body}</span></button>`;
  }).join('');
}

function vCheck(d) {
  if (!d.items.length) return `<div class="pad"><div class="empty"><h2>예상한 지적이 없습니다</h2><p class="mute">기준집의 기준에 걸리는 문장을 찾지 못했습니다.</p></div><div class="box"><div style="padding:8px 0">${lines(d, true)}</div></div></div>`;
  if (!d.items[ui.sel[d.id]]) ui.sel[d.id] = 0;
  const k = ui.sel[d.id];
  return `<div class="work"><section class="left"><div class="bar">초안</div><div class="doc">${lines(d)}</div>
  <div class="bar">점검 결과 <span class="mute">${d.items.length}개</span><span class="end mute">${d.items.filter(x => x.decision).length}개 처리함</span></div>
  <table><thead><tr><th>문장</th><th>지적</th><th class="lg md">기준</th><th>상태</th></tr></thead><tbody>${d.items.map((x, i) => `
    <tr class="${i === k ? 'on' : ''}" data-do="pick" data-a="${i}"><td class="mute">${x.line}</td><td><button class="rowbtn" data-k="r-${i}">${esc(x.question)}</button></td>
    <td class="lg md mute">${x.kind === 'number' ? '숫자 대조' : esc((critOf(x.criterion) || {}).text)}</td><td>${decision(x)}</td></tr>`).join('')}</tbody></table></section>${inspector(d, k)}</div>`;
}

function inspector(d, k) {
  const x = d.items[k], c = x.criterion && critOf(x.criterion), num = x.kind === 'number', a = x.decision && x.decision.action;
  return `<aside class="insp ${ui.open ? 'open' : ''}" aria-label="지적 상세"><div class="top">${num ? chip('숫자 불일치', 'r') : chip('예상 지적', 'a')}<span class="mute">문장 ${x.line}</span>
  <div class="end"><button class="ico" aria-label="이전 지적" data-k="pv" data-do="pick" data-a="${k - 1}" ${k ? '' : 'disabled'}>${ic('up')}</button><button class="ico" aria-label="다음 지적" data-k="nx" data-do="pick" data-a="${k + 1}" ${k < d.items.length - 1 ? '' : 'disabled'}>${ic('dn')}</button><button class="ico close" aria-label="닫기" data-k="cl" data-do="shut">${ic('x')}</button></div></div>
  <h2>${esc(x.question)}</h2>
  <div class="f"><h3>${num ? '확인한 내용' : '기준'}</h3><p>${esc(num ? x.reason : c && c.text)}</p>${c ? `<p class="mute">${c.scope === 'lab' ? '우리 연구실이 특히 보는 기준' : '학계 공통 기준'}, 연구원 ${c.people}명이 지적받음</p>` : ''}</div>
  ${x.ref ? `<div class="f"><h3>선행연구</h3><p>${esc(x.ref.text)} <a href="${link(x.ref.url)}" target="_blank" rel="noopener">${esc(x.ref.cite)}</a></p></div>` : ''}
  <div class="f"><h3>원래 문장</h3><p>${esc(sentence(d, x.line))}</p></div>
  <div class="f">${a === 'fixed' ? `<h3>고친 문장</h3><p>${esc(x.decision.text)}</p>` : a === 'kept' ? '<h3>결정</h3><p>원래 문장을 유지합니다.</p>' : `<label for="fix">고칠 문장</label><textarea id="fix" data-k="fix" rows="4" ${x.fix ? '' : 'placeholder="제안한 문장이 반박을 통과하지 못했습니다. 직접 적어 주세요."'}>${esc(x.fix)}</textarea>`}
  <div class="acts">${a ? '<button class="btn" data-k="ac" data-do="decide">되돌리기</button>' : '<button class="btn pri" data-k="ac" data-do="decide" data-a="fixed">초안에 반영</button><button class="btn" data-k="ke" data-do="decide" data-a="kept">그대로 유지</button>'}</div></div></aside>`;
}

function vMeet(d) {
  if (!checked(d)) return '<div class="pad"><div class="empty"><h2>아직 점검하지 않은 초안입니다</h2><p class="mute">점검을 먼저 해야 미팅 결과와 견줄 수 있습니다.</p><button class="btn pri" data-do="tab" data-a="check">점검 계획 보기</button></div></div>';
  if (!d.meeting) {
    const sample = LOCAL ? d.has_sample : d.sample && d.sample.meeting;
    return `<div class="pad"><div class="empty"><h2>미팅 기록이 없습니다</h2><p class="mute">${sample ? '미팅 기록을 넣으면 실제로 받은 지적과 예보를 견줍니다.' : `이름을 가린 미팅 기록을 준비한 뒤 Claude Code에서 /score-meeting ${d.id} (기록 파일) (가린 이름)을 실행해 주세요.`}</p>${sample ? '<button class="btn pri" data-k="load" data-do="sample">예시 미팅 기록 불러오기</button>' : ''}</div></div>`;
  }
  const p = comments(d), h = hits(d), missed = d.meeting.missed, all = h + missed.length;
  return `<div class="pad">${kpi([['적중률', pct(h, p.length), `예보 ${p.length}개 중 ${h}개`], ['포착률', pct(h, all), `받은 지적 ${all}개 중 ${h}개`], ['빗나간 예보', p.length - h, '미팅에서 안 나옴'], ['놓친 지적', missed.length, '예보하지 못함']])}
  <h2 class="h">예보한 지적</h2><div class="box"><table class="grade"><thead><tr><th>예상 지적</th><th>미팅에서 받은 지적</th><th>판정</th></tr></thead><tbody>${p.map(x => { const o = d.meeting.outcomes[x.id] || {}; return `
    <tr><td style="font-weight:550">${esc(x.question)}</td><td class="mute">${o.hit ? esc(o.said || '직접 표시함') : '없음'}</td><td><div class="seg" role="group" aria-label="판정"><button data-k="y${x.id}" data-do="hit" data-a="${x.id}" aria-pressed="${!!o.hit}">나왔음</button><button data-k="n${x.id}" data-do="miss" data-a="${x.id}" aria-pressed="${!o.hit}">안 나왔음</button></div></td></tr>`; }).join('')}</tbody></table></div>
  ${missed.length ? `<h2 class="h">놓친 지적</h2><div class="box"><table class="grade"><thead><tr><th>미팅에서 받은 지적</th><th>새 기준</th><th></th></tr></thead><tbody>${missed.map(m => `
    <tr><td style="font-weight:550">${esc(m.text)}</td><td class="mute">${esc(m.criterion)}</td><td class="num">${m.added ? chip('기준집에 추가함', 'g') : S.criteria.some(c => c.text === m.criterion) ? chip('이미 있는 기준') : `<button class="btn" data-k="ad${m.id}" data-do="add" data-a="${m.id}">기준집에 추가</button>`}</td></tr>`).join('')}</tbody></table></div>` : ''}</div>`;
}

function vCriteria() {
  const met = S.drafts.filter(d => d.meeting && checked(d));
  return `<div class="head"><div class="title"><h1>기준집</h1></div><p class="desc">랩미팅에서 나온 지적을 일반화한 기준입니다. 이름과 발언은 저장하지 않습니다.</p></div><div class="pad" style="padding-top:16px"><div class="box"><table><thead><tr><th>기준</th><th>구분</th><th class="num md">지적받은 연구원</th><th class="num md">예보</th><th class="num md">적중</th><th class="md">상태</th></tr></thead><tbody>${S.criteria.map(c => {
    const used = met.flatMap(d => comments(d).filter(x => x.criterion === c.id).map(x => isHit(d, x))), wait = c.status === 'pending';
    return `<tr><td style="font-weight:550">${esc(c.text)}${wait ? `<div class="acts"><button class="btn pri" data-k="cf-${c.id}" data-do="confirm" data-a="${c.id}/field">학계 공통으로 확정</button><button class="btn" data-k="cl-${c.id}" data-do="confirm" data-a="${c.id}/lab">우리 연구실로 확정</button><button class="btn" data-k="rj-${c.id}" data-do="reject" data-a="${c.id}">버리기</button></div>` : ''}</td>
    <td>${wait ? '' : c.scope === 'lab' ? chip('우리 연구실', 'b') : chip('학계 공통')}</td><td class="num md">${c.people}명</td><td class="num md">${used.length}회</td><td class="num md">${used.filter(Boolean).length}회</td><td class="md">${wait ? chip('확정 전', 'a') : chip('사용 중', 'g')}</td></tr>`;
  }).join('')}</tbody></table></div></div>`;
}

function vRuns() {
  const rows = S.drafts.filter(d => d.run.status !== 'waiting').sort((a, b) => (b.run.finished_at || '9').localeCompare(a.run.finished_at || '9'));
  return `<div class="head"><div class="title"><h1>실행 기록</h1></div><p class="desc">초안을 점검한 기록입니다. 행을 누르면 결과로 이동합니다.</p></div><div class="pad" style="padding-top:16px"><div class="box">${rows.length ? `<table><thead><tr><th>초안</th><th>결과</th><th class="num md">단계</th><th class="md">끝난 시각</th></tr></thead><tbody>${rows.map(d => {
    const n = d.items.length - comments(d).length;
    return `<tr data-do="go" data-a="draft/${d.id}"><td><button class="rowbtn" data-k="u-${d.id}">${esc(d.title)}</button></td><td>${checked(d) ? `지적 ${comments(d).length}개${n ? `, 숫자 불일치 ${n}개` : ''}` : chip(...status(d))}</td><td class="num md">${d.run.steps.filter(s => s.status === 'done').length} / ${d.run.steps.length}</td><td class="md mute nw">${day(d.run.finished_at)}</td></tr>`;
  }).join('')}</tbody></table>` : '<div class="empty"><h2>아직 점검한 초안이 없습니다</h2></div>'}</div></div>`;
}

function draw() {
  const r = route(), d = r.p === 'draft' && draftOf(r.id), act = document.activeElement;
  const k = act && act.dataset ? act.dataset.k : null, left = $('.left'), y = [left && left.scrollTop, $('#main').scrollTop];
  nav(r.p);
  $('#main').innerHTML = d ? vDraft(d) : r.p === 'criteria' ? vCriteria() : r.p === 'runs' ? vRuns() : vDrafts();
  if (left && $('.left')) $('.left').scrollTop = y[0];
  $('#main').scrollTop = y[1];
  if (k) {
    const f = $(`#main [data-k="${CSS.escape(k)}"]`);
    if (f && !f.disabled) { f.focus({ preventScroll: true }); if (k === 'q') f.setSelectionRange(ui.q.length, ui.q.length); }
  }
}

const on = {
  go: a => location.hash = '#/' + a,
  tab: a => { ui.tab[cur().id] = a; ui.open = false; draw(); },
  pick: a => { ui.sel[cur().id] = +a; ui.open = true; draw(); },
  shut: () => { ui.open = false; draw(); },
  decide: a => {
    const d = cur(), x = d.items[ui.sel[d.id]], text = a === 'fixed' ? $('#fix').value.trim() : null;
    if (a === 'fixed' && !text) return toast('고칠 문장을 적어 주세요.');
    send('decide', { draft: d.id, item: x.id, action: a || null, text }, a === 'fixed' ? '초안에 반영했습니다.' : a === 'kept' ? '원래 문장을 유지합니다.' : '되돌렸습니다.');
  },
  approve: async () => { const d = cur(); await send('approve', { draft: d.id }); if (!LOCAL) simulate(d); },
  copy: async a => { try { await navigator.clipboard.writeText(a); toast('복사했습니다.'); } catch { toast('복사하지 못했습니다. 직접 선택해 주세요.'); } },
  sample: () => send('sample-meeting', { draft: cur().id }),
  hit: a => send('outcome', { draft: cur().id, item: a, hit: true }),
  miss: a => send('outcome', { draft: cur().id, item: a, hit: false }),
  add: a => send('add-criterion', { draft: cur().id, missed: a }, '기준집에 추가했습니다. 기준집에서 확정해 주세요.'),
  confirm: a => { const [criterion, scope] = a.split('/'); send('confirm-criterion', { criterion, scope }, '기준으로 확정했습니다.'); },
  reject: a => send('reject-criterion', { criterion: a }, '기준 후보를 버렸습니다.'),
  save: () => {
    const d = cur(), text = d.title + '\n' + d.lines.map(l => {
      if (l.type === 'heading') return '\n' + l.text;
      const x = fixedOn(d, l.no);
      return x ? x.decision.text : l.text;
    }).join('\n') + '\n';
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([text], { type: 'text/plain;charset=utf-8' }));
    a.download = d.title + '.txt'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
};
document.addEventListener('click', e => { const b = e.target.closest('[data-do]'); if (b && !b.disabled) on[b.dataset.do](b.dataset.a); });
document.addEventListener('input', e => {
  if (e.target.id === 'q') { ui.q = e.target.value; if (!e.isComposing) draw(); }
  if (e.target.id === 'fil') { ui.status = e.target.value; draw(); }
});
document.addEventListener('compositionend', e => { if (e.target.id === 'q') { ui.q = e.target.value; draw(); } });
document.addEventListener('keydown', e => { if (e.key === 'Escape' && ui.open) { ui.open = false; draw(); } });
addEventListener('hashchange', () => { ui.open = false; draw(); $('#main').scrollTop = 0; scrollTo(0, 0); });
if (LOCAL) setInterval(poll, 2000);
draw();
