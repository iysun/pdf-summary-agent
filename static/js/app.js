const API = "/api/v1";

const $ = (sel) => document.querySelector(sel);

const dropzone = $("#dropzone");
const fileInput = $("#file-input");
const uploadStatus = $("#upload-status");
const docList = $("#doc-list");
const listEmpty = $("#list-empty");
const btnRefresh = $("#btn-refresh");

const detailEmpty = $("#detail-empty");
const detailView = $("#detail-view");
const detailFilename = $("#detail-filename");
const detailMeta = $("#detail-meta");
const detailBadge = $("#detail-badge");
const detailError = $("#detail-error");
const detailSummary = $("#detail-summary");
const summaryText = $("#summary-text");
const detailKeyinfo = $("#detail-keyinfo");
const keyinfoGrid = $("#keyinfo-grid");

let activeId = null;
let pollTimer = null;

const STATUS_LABEL = {
  pending: "等待中",
  processing: "分析中",
  completed: "已完成",
  failed: "失败",
};

const ENTITY_LABEL = {
  people: "人物",
  organizations: "机构",
  locations: "地点",
  other: "其他",
};

function showUploadStatus(msg, isError = false) {
  uploadStatus.hidden = false;
  uploadStatus.textContent = msg;
  uploadStatus.style.color = isError ? "var(--error)" : "var(--accent)";
}

function formatTime(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleString("zh-CN");
}

async function api(path, options = {}) {
  const res = await fetch(`${API}${path}`, options);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    const detail = err.detail;
    const msg = Array.isArray(detail)
      ? detail.map((d) => d.msg || d).join("; ")
      : detail || res.statusText || "请求失败";
    throw new Error(msg);
  }
  return res.json();
}

async function loadDocuments() {
  const data = await api("/documents?limit=50");
  listEmpty.hidden = data.items.length > 0;
  docList.innerHTML = "";

  for (const item of data.items) {
    const li = document.createElement("li");
    li.className = "doc-item" + (item.id === activeId ? " active" : "");
    li.dataset.id = String(item.id);
    li.innerHTML = `
      <span class="doc-item-name">${escapeHtml(item.filename)}</span>
      <span class="doc-item-meta">
        <span class="badge badge-${item.status}">${STATUS_LABEL[item.status] || item.status}</span>
        <span>${formatTime(item.created_at)}</span>
      </span>
    `;
    li.addEventListener("click", () => selectDocument(item.id));
    docList.appendChild(li);
  }
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

async function selectDocument(id) {
  activeId = id;
  await loadDocuments();
  await showDocument(id);
}

async function showDocument(id) {
  const doc = await api(`/documents/${id}`);
  detailEmpty.hidden = true;
  detailView.hidden = false;

  detailFilename.textContent = doc.filename;
  detailMeta.textContent = `#${doc.id} · ${formatTime(doc.created_at)}`;
  detailBadge.textContent = STATUS_LABEL[doc.status] || doc.status;
  detailBadge.className = `badge badge-${doc.status}`;

  if (doc.status === "processing" || doc.status === "pending") {
    detailError.hidden = true;
    detailSummary.hidden = true;
    detailKeyinfo.hidden = true;
    startPolling(id);
    return;
  }

  stopPolling();

  if (doc.status === "failed") {
    detailError.hidden = false;
    detailError.textContent = doc.error_message || "分析失败";
    detailSummary.hidden = true;
    detailKeyinfo.hidden = true;
    return;
  }

  detailError.hidden = true;
  detailSummary.hidden = false;
  summaryText.textContent = doc.summary || "（无摘要）";

  renderKeyInfo(doc.key_info);
}

function renderKeyInfo(keyInfo) {
  if (!keyInfo) {
    detailKeyinfo.hidden = true;
    return;
  }

  detailKeyinfo.hidden = false;
  keyinfoGrid.innerHTML = "";

  if (keyInfo.title) {
    keyinfoGrid.appendChild(card("标题", keyInfo.title, false));
  }

  if (keyInfo.topics?.length) {
    keyinfoGrid.appendChild(card("主题", keyInfo.topics, true));
  }

  if (keyInfo.key_points?.length) {
    keyinfoGrid.appendChild(card("要点", keyInfo.key_points, false, true));
  }

  if (keyInfo.dates?.length) {
    keyinfoGrid.appendChild(card("日期", keyInfo.dates, false, true));
  }

  if (keyInfo.action_items?.length) {
    keyinfoGrid.appendChild(card("行动项", keyInfo.action_items, false, true));
  }

  const entities = keyInfo.entities || {};
  for (const [key, values] of Object.entries(entities)) {
    if (values?.length) {
      keyinfoGrid.appendChild(
        card(ENTITY_LABEL[key] || key, values, false, true)
      );
    }
  }

  if (!keyinfoGrid.children.length) {
    const p = document.createElement("p");
    p.className = "ki-empty";
    p.textContent = "未提取到结构化关键信息";
    keyinfoGrid.appendChild(p);
  }
}

function card(title, content, isTags = false, isList = false) {
  const el = document.createElement("div");
  el.className = "ki-card";
  const h4 = document.createElement("h4");
  h4.textContent = title;
  el.appendChild(h4);

  if (isTags) {
    const ul = document.createElement("ul");
    ul.className = "tags";
    for (const t of content) {
      const li = document.createElement("li");
      li.className = "tag";
      li.textContent = t;
      ul.appendChild(li);
    }
    el.appendChild(ul);
  } else if (isList) {
    const ul = document.createElement("ul");
    for (const item of content) {
      const li = document.createElement("li");
      li.textContent = item;
      ul.appendChild(li);
    }
    el.appendChild(ul);
  } else {
    const p = document.createElement("p");
    p.textContent = content;
    el.appendChild(p);
  }

  return el;
}

function startPolling(id) {
  stopPolling();
  pollTimer = setInterval(async () => {
    try {
      const doc = await api(`/documents/${id}`);
      if (doc.status === "completed" || doc.status === "failed") {
        stopPolling();
        await showDocument(id);
        await loadDocuments();
      }
    } catch {
      stopPolling();
    }
  }, 2000);
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

async function uploadFile(file) {
  if (!file.name.toLowerCase().endsWith(".pdf")) {
    showUploadStatus("请选择 PDF 文件", true);
    return;
  }

  showUploadStatus("上传中…");
  const form = new FormData();
  form.append("file", file);

  try {
    const res = await api("/documents", { method: "POST", body: form });
    showUploadStatus(res.message || "已上传");
    await loadDocuments();
    await selectDocument(res.id);
  } catch (e) {
    showUploadStatus(e.message, true);
  }
}

dropzone.addEventListener("click", () => fileInput.click());
dropzone.addEventListener("keydown", (e) => {
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    fileInput.click();
  }
});

fileInput.addEventListener("change", () => {
  const file = fileInput.files?.[0];
  if (file) uploadFile(file);
  fileInput.value = "";
});

dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.classList.add("dragover");
});

dropzone.addEventListener("dragleave", () => {
  dropzone.classList.remove("dragover");
});

dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("dragover");
  const file = e.dataTransfer.files?.[0];
  if (file) uploadFile(file);
});

btnRefresh.addEventListener("click", () => loadDocuments());

loadDocuments().catch((e) => {
  listEmpty.textContent = "无法加载列表：" + e.message;
});
