const $ = id => document.getElementById(id);
const player = $('player'), editor = $('editor'), listen = $('listen');
const clock = seconds => Math.floor(seconds / 60) + ':' + String(Math.floor(seconds % 60)).padStart(2, '0');
let current = null;

function paint(card, playing, fraction) {
  card.setAttribute('aria-pressed', String(playing));
  card.querySelector('.state').textContent = playing ? '正在播放' : fraction > 0 ? '继续' : '播放';
  card.querySelector('.progress').style.width = (fraction * 100 || 0) + '%';
}
function stopPlayback() {
  player.pause();
  if (current) paint(current, false, 0);
  current = null;
  player.removeAttribute('src');
  player.load();
}
function toggle(card, url) {
  $('notice').textContent = '';
  if (current !== card) {
    stopPlayback();
    current = card;
    player.src = url;
  } else if (!player.paused) {
    player.pause();
    return;
  }
  player.play().catch(err => {
    if (current === card && err.name !== 'AbortError') {
      stopPlayback();
      $('notice').textContent = '这段声音暂时无法播放，请检查连接或录音格式。';
    }
  });
}
for (const name of ['play', 'pause', 'timeupdate', 'ended']) {
  player.addEventListener(name, () => {
    if (current) paint(current, !player.paused, player.ended ? 0 : player.currentTime / player.duration || 0);
  });
}
function showTranscript(panel, item) {
  const t = item.transcript;
  const path = '/api/memories/' + item.id;
  const busy = ['pending', 'processing'].includes(t.status);
  const text = document.createElement('p');
  text.textContent = t.text;
  const note = document.createElement('small');
  note.textContent = busy ? '原声已保存，正在转写…' :
    t.status === 'failed' ? '原声已保存。' + t.error :
    t.status === 'not_requested' ? '尚未转写' : t.corrected ? '已校对' : '机器转写';
  panel.replaceChildren(text, note);
  function action(label, url, method, body) {
    const button = document.createElement('button');
    button.textContent = label;
    button.onclick = async () => {
      if (method === 'PATCH') {
        const value = prompt('校对文字（不会修改录音）', t.text);
        if (value === null) return;
        body = JSON.stringify({text: value});
      }
      button.disabled = true;
      try {
        const res = await fetch(url, {method, headers:{'Content-Type':'application/json'}, body});
        if (!res.ok) throw Error();
        showTranscript(panel, await res.json());
      } catch {
        button.disabled = false;
        note.textContent = '操作失败，请重试。';
      }
    };
    panel.append(button);
  }
  if (busy) {
    setTimeout(async () => {
      if (!panel.isConnected) return;
      try {
        const res = await fetch(path);
        if (!res.ok) throw Error();
        showTranscript(panel, await res.json());
      } catch {
        note.textContent = '暂时无法读取转写进度，请刷新。';
        action('刷新', path, 'GET');
      }
    }, 1500);
  } else {
    if (t.status !== 'done') action('重新转写', path + '/transcribe', 'POST');
    action('校对', path + '/transcript', 'PATCH');
  }
}
function appendCard(parent, item, first = false) {
  const card = $('card').content.firstElementChild.cloneNode(true);
  if (item.preview_url) card.querySelector('img').src = item.preview_url;
  else card.querySelector('.image').classList.add('voice');
  card.querySelector('strong').textContent = item.title || new Date(item.created_at).toLocaleString('zh-CN', {
    month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false
  });
  card.querySelector('.time').textContent = clock(Math.round(item.duration_ms / 1000));
  card.onclick = () => toggle(card, item.audio_url);
  const entry = document.createElement('article');
  entry.append(card);
  if (item.transcript) {
    const panel = document.createElement('div');
    panel.className = 'transcript';
    entry.append(panel);
    showTranscript(panel, item);
  }
  if (first) parent.prepend(entry);
  else parent.append(entry);
}
['清晨的湖', '外婆家的橘子', '回家的列车'].forEach((title, i) => {
  const base = '/demo/' + (i + 1);
  appendCard($('sample'), {title, preview_url: base + '.svg', audio_url: base + '.mp3',
    duration_ms: [7730, 7170, 7340][i]});
});
async function loadAlbum() {
  try {
    const res = await fetch('/api/memories');
    if (!res.ok) throw Error();
    const rows = await res.json();
    rows.forEach(row => appendCard($('mine'), row));
    $('examples').hidden = rows.length > 0;
    $('notice').textContent = '';
    $('add').disabled = false;
  } catch {
    $('notice').textContent = '相册连接失败，请检查服务后刷新。';
  }
}
loadAlbum();

let audio, photoUrl, audioUrl, recorder, timer, pending = false, saving = false, session = 0;
let requestId;
const canRecord = !!(navigator.mediaDevices?.getUserMedia && window.MediaRecorder);
function update() {
  const busy = !!recorder || pending || saving;
  $('save').disabled = busy || !audio || !$('photo').files.length;
  $('file').disabled = busy;
  $('photo').disabled = saving;
  $('record').disabled = !canRecord || saving || pending;
  $('cancel').disabled = saving;
}
function useAudio(blob) {
  requestId = undefined;
  listen.pause();
  if (audioUrl) URL.revokeObjectURL(audioUrl);
  audio = blob;
  audioUrl = URL.createObjectURL(blob);
  listen.src = audioUrl;
  listen.hidden = false;
  $('status').textContent = '可以先试听，确认后保存。';
  update();
}
function endRecording() {
  clearInterval(timer);
  if (recorder && recorder.state !== 'inactive') recorder.stop();
  recorder?.stream.getTracks().forEach(track => track.stop());
  $('record').textContent = '开始录音';
  $('record').classList.remove('live');
}
function closeEditor() {
  session++;
  endRecording();
  recorder = audio = null;
  pending = saving = false;
  listen.pause();
  listen.removeAttribute('src');
  listen.load();
  listen.hidden = $('preview').hidden = true;
  $('preview').removeAttribute('src');
  $('pickPhoto').querySelector('span').textContent = '＋ 选择照片';
  $('photo').value = $('file').value = '';
  if (photoUrl) URL.revokeObjectURL(photoUrl);
  if (audioUrl) URL.revokeObjectURL(audioUrl);
  photoUrl = audioUrl = null;
  editor.close();
}
$('add').onclick = () => {
  stopPlayback();
  $('status').textContent = canRecord ? '选一张照片，再录一段话或选择已有录音。' : '当前环境无法直接录音，请选择已有录音。';
  update();
  editor.showModal();
};
$('cancel').onclick = closeEditor;
editor.oncancel = event => { event.preventDefault(); if (!saving) closeEditor(); };
$('photo').onchange = () => {
  requestId = undefined;
  const file = $('photo').files[0];
  if (photoUrl) URL.revokeObjectURL(photoUrl);
  if (file) {
    photoUrl = URL.createObjectURL(file);
    $('preview').src = photoUrl;
    $('preview').hidden = false;
    $('pickPhoto').querySelector('span').textContent = '更换照片';
  } else $('preview').hidden = true;
  update();
};
$('file').onchange = () => {
  if ($('file').files[0]) useAudio($('file').files[0]);
};
$('record').onclick = async () => {
  if (recorder) { endRecording(); return; }
  const id = session;
  pending = true;
  listen.pause();
  update();
  $('status').textContent = '请允许使用麦克风。';
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({audio: true});
    if (id !== session) { stream.getTracks().forEach(t => t.stop()); return; }
    const chunks = [];
    const rec = new MediaRecorder(stream);
    rec.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
    rec.onstop = () => {
      if (id !== session) return;
      endRecording();
      recorder = null;
      if (chunks.length) useAudio(new Blob(chunks, {type: rec.mimeType || chunks[0].type}));
      else $('status').textContent = '没有录到声音，请重试。';
      update();
    };
    rec.start();
    recorder = rec;
    listen.hidden = true;
    $('record').textContent = '停止录音';
    $('record').classList.add('live');
    $('status').textContent = '录音中 0:00';
    const start = Date.now();
    timer = setInterval(() => {
      const elapsed = (Date.now() - start) / 1000;
      $('status').textContent = '录音中 ' + clock(elapsed);
      if (elapsed >= 599) endRecording();
    }, 250);
  } catch {
    stream?.getTracks().forEach(t => t.stop());
    if (id === session) $('status').textContent = '未能使用麦克风。请检查授权后重试，或选择录音。';
  } finally {
    if (id === session) { pending = false; update(); }
  }
};
$('save').onclick = async () => {
  if ($('save').disabled) return;
  saving = true;
  update();
  listen.pause();
  $('status').textContent = '正在保存照片和原声…';
  const data = new FormData();
  data.append('photo', $('photo').files[0]);
  data.append('audio', audio, audio.name || 'recording');
  data.append('language', $('language').value);
  try {
    requestId ??= globalThis.crypto?.randomUUID?.();
    const headers = requestId ? {'Idempotency-Key':requestId} : {};
    const res = await fetch('/api/memories', {method:'POST', headers, body:data});
    const result = await res.json();
    if (!res.ok) {
      $('status').textContent = typeof result.detail === 'string' ? result.detail : '请检查照片和录音。';
      return;
    }
    closeEditor();
    appendCard($('mine'), result, true);
    $('examples').hidden = true;
    $('notice').textContent = '';
    window.scrollTo(0, 0);
  } catch {
    $('status').textContent = '连接中断，未能确认保存结果。请检查服务。';
  } finally { saving = false; update(); }
};
