"use strict";

const byId = (id) => document.getElementById(id);
const standardClasses = [
  {name: "D00", description: "Longitudinal crack", color: "#2ed3ff"},
  {name: "D10", description: "Transverse crack", color: "#ffd640"},
  {name: "D20", description: "Alligator cracking", color: "#61e776"},
  {name: "D40", description: "Pothole", color: "#ff4d53"},
  {name: "sunken manhole", description: "Open or recessed cover", color: "#ffa445"},
];
const state = {
  token: "", dataset: null, index: -1, photo: null, selected: -1, activeClass: "sunken manhole",
  tool: "draw", zoom: 1, scale: 1, history: [], dirty: false, busy: false, gesture: null,
  folderAction: "open",
};
const viewport = byId("viewport");
const surface = byId("surface");
const dialog = byId("folder-dialog");
const clamp = (value, min, max) => Math.max(min, Math.min(max, value));

function element(tag, className, text) {
  const node = document.createElement(tag);
  node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function setStatus(message, error = false) {
  byId("status").textContent = message;
  byId("status").classList.toggle("error", error);
}

async function request(path, data) {
  const options = data === undefined ? {} : {
    method: "POST",
    headers: {"Content-Type": "application/json", "X-Editor-Token": state.token},
    body: JSON.stringify(data),
  };
  const response = await fetch(path, options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "The editor could not complete the request.");
  return result;
}

function updateControls() {
  byId("previous").disabled = state.busy || state.index <= 0;
  byId("next").disabled = state.busy || !state.dataset || state.index >= state.dataset.photos.length - 1;
  byId("save").disabled = state.busy || !state.photo || (!state.dirty && state.photo.revision !== null);
  byId("open").disabled = state.busy;
  byId("export").disabled = state.busy || !state.dataset;
  byId("undo").disabled = state.busy || !state.history.length;
  for (const id of ["draw-tool", "select-tool", "zoom-in", "zoom-out", "fit", "difficult", "remove"]) {
    byId(id).disabled = state.busy || !state.photo;
  }
}

async function run(work) {
  if (state.busy) return;
  state.busy = true;
  updateControls();
  try {
    await work();
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    state.busy = false;
    updateControls();
  }
}

function renderLibrary(scroll = false) {
  const container = byId("photo-list");
  const previousScroll = container.scrollTop;
  container.replaceChildren();
  if (!state.dataset) return;
  const filter = byId("search").value.trim().toLowerCase();
  let active = null;
  state.dataset.photos.forEach((photo, index) => {
    if (!photo.name.toLowerCase().includes(filter)) return;
    const row = element("button", "photo-row");
    row.type = "button";
    row.title = photo.name;
    row.setAttribute("aria-current", String(index === state.index));
    const dot = element("span", photo.hasXml ? "row-dot saved" : "row-dot");
    dot.title = photo.hasXml ? "Has an XML annotation" : "Awaiting annotation";
    row.append(element("span", "row-number", String(index + 1).padStart(2, "0")),
               element("span", "row-label", photo.name), dot);
    row.addEventListener("click", () => navigate(index));
    container.append(row);
    if (index === state.index) active = row;
  });
  if (!container.childElementCount) container.append(element("p", "empty-list", "No matching photos."));
  container.scrollTop = previousScroll;
  if (scroll) active?.scrollIntoView({block: "nearest", inline: "nearest"});
}

function palette() {
  const names = new Set(standardClasses.map((entry) => entry.name));
  const classes = [...standardClasses];
  for (const name of [state.activeClass, ...(state.photo?.boxes.map((box) => box.name) || [])]) {
    if (!names.has(name)) {
      names.add(name);
      classes.push({name, description: "Existing dataset class", color: "#babbf8"});
    }
  }
  return classes;
}

function renderInspector() {
  const classes = byId("classes");
  const boxes = state.photo?.boxes || [];
  const chosen = boxes[state.selected];
  const instructions = chosen ? "Choose a class to relabel the selected box."
    : state.tool === "draw" ? "Choose a class, then drag over the damage."
    : "Click a box to edit it, or drag it to move it.";
  byId("class-instructions").textContent = instructions;
  classes.replaceChildren();
  const entries = palette();
  entries.forEach((entry, index) => {
    const row = element("button", "class-button");
    row.type = "button";
    row.style.setProperty("--box-color", entry.color);
    row.setAttribute("aria-pressed", String((chosen ? chosen.name : state.activeClass) === entry.name));
    row.disabled = !state.photo;
    const label = element("span", "class-label");
    label.append(element("strong", "", entry.name), element("small", "", entry.description));
    row.append(element("span", "swatch"), label);
    if (index < standardClasses.length) row.append(element("kbd", "", index + 1));
    row.addEventListener("click", () => chooseClass(entry.name));
    classes.append(row);
  });

  const list = byId("box-list");
  list.replaceChildren();
  byId("box-count").textContent = boxes.length;
  boxes.forEach((box, index) => {
    const row = element("button", "box-row");
    row.type = "button";
    row.setAttribute("aria-pressed", String(index === state.selected));
    row.style.setProperty("--box-color", entries.find((entry) => entry.name === box.name).color);
    row.append(element("span", "swatch"),
               element("span", "row-label", box.difficult ? box.name + "?" : box.name),
               element("span", "row-number", index + 1));
    row.addEventListener("click", () => selectBox(index));
    list.append(row);
  });
  if (!boxes.length) {
    list.append(element("p", "empty-list", state.photo ? "No boxes on this photo." : "No photo loaded."));
  }
  byId("selected-tools").hidden = !chosen;
  byId("difficult").checked = chosen?.difficult || false;
  updateControls();
}

function overlay(box, color, width, height, {active = false, preview = false} = {}) {
  const [left, top, right, bottom] = box.coords;
  const x = Math.max(left - 1, 0);
  const y = Math.max(top - 1, 0);
  const node = element("div", "annotation");
  node.classList.toggle("active", active);
  node.classList.toggle("preview", preview);
  node.style.setProperty("--box-color", color);
  node.style.left = (x / width) * 100 + "%";
  node.style.top = (y / height) * 100 + "%";
  node.style.width = ((right - x) / width) * 100 + "%";
  node.style.height = ((bottom - y) / height) * 100 + "%";
  const caption = element("span", y * state.scale < 16 ? "caption inside" : "caption",
                          box.name + (box.difficult ? "?" : ""));
  node.append(caption);
  if (active) {
    for (const corner of ["tl", "tr", "bl", "br"]) node.append(element("span", "handle " + corner));
  }
  return node;
}

function renderOverlays() {
  const container = byId("overlays");
  container.replaceChildren();
  if (!state.photo) return;
  const {boxes, width, height} = state.photo;
  const colors = new Map(palette().map((entry) => [entry.name, entry.color]));
  const gesture = state.gesture;
  boxes.forEach((box, index) => {
    if (index === state.selected) return;
    container.append(overlay(box, colors.get(box.name), width, height));
  });
  const selected = boxes[state.selected];
  if (selected) {
    const coords = gesture?.preview && gesture.type !== "draw" ? gesture.preview : selected.coords;
    container.append(overlay({...selected, coords}, colors.get(selected.name), width, height, {active: true}));
  }
  if (gesture?.type === "draw" && gesture.preview) {
    const box = {name: state.activeClass, coords: gesture.preview};
    container.append(overlay(box, colors.get(box.name), width, height, {preview: true}));
  }
}

function renderEdited() {
  renderInspector();
  renderOverlays();
}

function layoutPhoto(center = false) {
  if (!state.photo) return;
  const {width, height} = state.photo;
  const fit = Math.min((viewport.clientWidth - 36) / width, (viewport.clientHeight - 36) / height);
  if (fit <= 0) return;
  state.scale = Math.min(1, fit) * state.zoom;
  surface.style.width = width * state.scale + "px";
  surface.style.height = height * state.scale + "px";
  byId("photo-info").textContent = width + " × " + height + "  ·  " + Math.round(state.scale * 100) + "%";
  if (center) {
    viewport.scrollLeft = (viewport.scrollWidth - viewport.clientWidth) / 2;
    viewport.scrollTop = (viewport.scrollHeight - viewport.clientHeight) / 2;
  }
  renderOverlays();
}

function changeZoom(factor) {
  if (!state.photo || state.gesture) return;
  state.zoom = factor ? clamp(state.zoom * factor, 1, 8) : 1;
  layoutPhoto(true);
}

function showDataset(dataset) {
  state.dataset = dataset;
  state.index = -1;
  byId("search").value = "";
  byId("dataset-name").textContent = dataset.folder.split(/[\\/]/).pop() || dataset.folder;
  byId("dataset-name").title = dataset.folder;
  byId("dataset-description").textContent = dataset.photos.length + " photos";
  return loadPhoto(0);
}

async function loadPhoto(index) {
  state.index = index;
  state.photo = null;
  state.selected = -1;
  state.history = [];
  state.dirty = false;
  state.zoom = 1;
  const photo = state.dataset.photos[index];
  const url = "/api/" + state.dataset.dataset + "/photo/" + index;
  byId("position").textContent = (index + 1) + " / " + state.dataset.photos.length;
  byId("stage").hidden = true;
  byId("empty-state").hidden = false;
  byId("empty-state").textContent = "Opening photo…";
  byId("photo-name").textContent = photo.name;
  byId("photo-info").textContent = "";
  renderLibrary(true);
  renderEdited();
  setStatus("Opening " + photo.name + "…");
  try {
    const image = byId("photo");
    image.alt = photo.name;
    image.src = url + "/image";
    const [details] = await Promise.all([request(url + "/labels"), image.decode()]);
    state.photo = details;
    byId("empty-state").hidden = true;
    byId("stage").hidden = false;
    layoutPhoto(true);
    renderEdited();
    setStatus(details.revision === null
      ? "No XML yet. Save this photo to keep it as a negative example if it has no visible damage."
      : "Changes are saved when you move to another photo.");
  } catch (error) {
    byId("empty-state").textContent = "Could not open this photo or its annotations.";
    throw error;
  }
}

async function savePhoto() {
  if (!state.photo) return;
  const result = await request("/api/save", {
    dataset: state.dataset.dataset, index: state.index,
    boxes: state.photo.boxes, revision: state.photo.revision,
  });
  state.photo = result;
  state.dirty = false;
  state.history = [];
  state.dataset.photos[state.index].hasXml = true;
  renderLibrary();
  renderEdited();
  setStatus("Saved " + state.dataset.photos[state.index].name + ".");
}

function navigate(index) {
  if (!state.dataset || index === state.index || index < 0 || index >= state.dataset.photos.length) return;
  run(async () => {
    if (state.dirty) await savePhoto();
    await loadPhoto(index);
  });
}

function selectBox(index) {
  state.selected = index;
  renderEdited();
}

function edit(change, selected = state.selected) {
  if (state.busy || !state.photo) return;
  state.history.push({boxes: structuredClone(state.photo.boxes), selected: state.selected, dirty: state.dirty});
  change(state.photo.boxes);
  state.dirty = true;
  state.selected = selected;
  renderEdited();
  setStatus("Unsaved changes. Save annotations or move to another photo.");
}

function undo() {
  if (state.busy || !state.history.length) return;
  const previous = state.history.pop();
  state.photo.boxes = previous.boxes;
  state.selected = previous.selected;
  state.dirty = previous.dirty;
  renderEdited();
  setStatus(state.dirty ? "Change undone. There are unsaved changes." : "All unsaved changes undone.");
}

function chooseClass(name) {
  if (!state.photo || state.busy) return;
  state.activeClass = name;
  const index = state.selected;
  if (index >= 0 && state.photo.boxes[index].name !== name) {
    edit((boxes) => { boxes[index].name = name; });
  } else {
    renderInspector();
  }
}

function setTool(tool) {
  state.tool = tool;
  surface.dataset.tool = tool;
  byId("draw-tool").setAttribute("aria-pressed", String(tool === "draw"));
  byId("select-tool").setAttribute("aria-pressed", String(tool === "select"));
  if (tool === "draw") selectBox(-1);
  else renderInspector();
}

function point(event) {
  const rect = surface.getBoundingClientRect();
  return [
    clamp((event.clientX - rect.left) * state.photo.width / rect.width, 0, state.photo.width),
    clamp((event.clientY - rect.top) * state.photo.height / rect.height, 0, state.photo.height),
  ];
}

function hitBox([x, y]) {
  const matches = state.photo.boxes.map((box, index) => ({coords: box.coords, index}))
    .filter(({coords: [l, t, r, b]}) => x >= l - 1 && y >= t - 1 && x <= r && y <= b);
  const area = ({coords: [l, t, r, b]}) => (r - l + 1) * (b - t + 1);
  return matches.sort((a, b) => area(a) - area(b) || b.index - a.index)[0]?.index ?? -1;
}

function hitHandle([x, y]) {
  const box = state.photo.boxes[state.selected];
  if (!box) return null;
  const [l, t, r, b] = box.coords;
  const tolerance = 6 / state.scale;
  const corners = {tl: [l - 1, t - 1], tr: [r, t - 1], bl: [l - 1, b], br: [r, b]};
  return Object.entries(corners).filter(([, p]) => Math.abs(x - p[0]) <= tolerance && Math.abs(y - p[1]) <= tolerance)
    .sort(([, a], [, b]) => Math.hypot(x - a[0], y - a[1]) - Math.hypot(x - b[0], y - b[1]))[0]?.[0] || null;
}

function beginGesture(event) {
  if (event.button !== 0 || !state.photo || state.busy || state.gesture) return;
  viewport.focus({preventScroll: true});
  const start = point(event);
  const corner = hitHandle(start);
  const hit = corner ? state.selected : hitBox(start);
  const type = corner ? "resize" : state.tool === "draw" ? "draw" : hit >= 0 ? "move" : "select";
  state.gesture = {pointer: event.pointerId, start, client: [event.clientX, event.clientY], hit, corner, type,
                   original: state.photo.boxes[hit]?.coords, preview: null};
  if (state.tool === "select" || corner) selectBox(hit);
  surface.setPointerCapture(event.pointerId);
}

function updateGesture(event) {
  const gesture = state.gesture;
  if (!gesture || gesture.pointer !== event.pointerId) return;
  if (Math.hypot(event.clientX - gesture.client[0], event.clientY - gesture.client[1]) < 4 && !gesture.preview) return;
  const [x, y] = point(event);
  const [sx, sy] = gesture.start;
  const {width, height} = state.photo;
  if (gesture.type === "draw") {
    const left = clamp(Math.floor(Math.min(x, sx)) + 1, 1, width);
    const top = clamp(Math.floor(Math.min(y, sy)) + 1, 1, height);
    const right = clamp(Math.ceil(Math.max(x, sx)), 1, width);
    const bottom = clamp(Math.ceil(Math.max(y, sy)), 1, height);
    gesture.preview = left < right && top < bottom ? [left, top, right, bottom] : null;
  } else if (gesture.type === "move") {
    const [l, t, r, b] = gesture.original;
    const dx = clamp(Math.round(x - sx), Math.min(1, l) - l, width - r);
    const dy = clamp(Math.round(y - sy), Math.min(1, t) - t, height - b);
    gesture.preview = [l + dx, t + dy, r + dx, b + dy];
  } else if (gesture.type === "resize") {
    const [l, t, r, b] = gesture.original;
    const [vertical, horizontal] = gesture.corner;
    gesture.preview = [
      horizontal === "l" ? clamp(l + Math.round(x - sx), Math.min(1, l), r - 1) : l,
      vertical === "t" ? clamp(t + Math.round(y - sy), Math.min(1, t), b - 1) : t,
      horizontal === "r" ? clamp(r + Math.round(x - sx), l + 1, width) : r,
      vertical === "b" ? clamp(b + Math.round(y - sy), t + 1, height) : b,
    ];
  }
  renderOverlays();
}

function endGesture(event) {
  const gesture = state.gesture;
  if (!gesture || gesture.pointer !== event.pointerId) return;
  updateGesture(event);
  state.gesture = null;
  if (!gesture.preview) {
    selectBox(gesture.hit);
  } else if (gesture.type === "draw") {
    edit((boxes) => boxes.push({
      ref: null, name: state.activeClass, coords: gesture.preview, difficult: false,
    }), -1);
  } else if (gesture.preview.some((value, index) => value !== gesture.original[index])) {
    edit((boxes) => { boxes[gesture.hit].coords = gesture.preview; }, gesture.hit);
  } else {
    renderOverlays();
  }
}

function removeBox() {
  const index = state.selected;
  if (index >= 0) edit((boxes) => boxes.splice(index, 1), -1);
}

function showFolderDialog(action) {
  state.folderAction = action;
  const opening = action === "open";
  const unreviewed = state.dataset?.photos.filter((photo) => !photo.hasXml).length || 0;
  byId("dialog-title").textContent = opening ? "Open folder" : "Export dataset";
  byId("dialog-help").textContent = opening
    ? "Choose a dataset root or a folder containing JPEG or PNG photos."
    : "Choose a destination folder. The editor creates a new dataset with photos and XML annotations."
      + (unreviewed ? " Photos without XML (" + unreviewed + ") are exported with empty annotations." : "");
  byId("folder-path").value = "";
  byId("folder-error").textContent = "";
  byId("confirm").textContent = opening ? "Open" : "Export";
  dialog.showModal();
}

async function submitFolder(browse) {
  const path = byId("folder-path").value.trim();
  if (!browse && !path) {
    byId("folder-error").textContent = "Enter a folder path or choose Browse.";
    return;
  }
  const action = state.folderAction;
  await run(async () => {
    byId("folder-error").textContent = "";
    const buttons = Array.from(dialog.querySelectorAll("button, input"));
    buttons.forEach((button) => { button.disabled = true; });
    try {
      if (state.dirty) await savePhoto();
      const result = await request("/api/" + action, {dataset: state.dataset?.dataset, path: browse ? null : path});
      if (!result) return;
      dialog.close();
      if (action === "open") {
        await showDataset(result);
      } else {
        setStatus("Exported " + result.count + " photos and XML annotations to " + result.folder);
      }
    } catch (error) {
      if (dialog.open) byId("folder-error").textContent = error.message;
      else throw error;
    } finally {
      buttons.forEach((button) => { button.disabled = false; });
    }
  });
}

byId("open").addEventListener("click", () => showFolderDialog("open"));
byId("export").addEventListener("click", () => showFolderDialog("export"));
byId("save").addEventListener("click", () => run(savePhoto));
byId("folder-form").addEventListener("submit", (event) => { event.preventDefault(); submitFolder(false); });
byId("browse").addEventListener("click", () => submitFolder(true));
byId("cancel").addEventListener("click", () => dialog.close());
dialog.addEventListener("cancel", (event) => { if (state.busy) event.preventDefault(); });
byId("previous").addEventListener("click", () => navigate(state.index - 1));
byId("next").addEventListener("click", () => navigate(state.index + 1));
byId("search").addEventListener("input", () => renderLibrary());
byId("draw-tool").addEventListener("click", () => setTool("draw"));
byId("select-tool").addEventListener("click", () => setTool("select"));
byId("zoom-in").addEventListener("click", () => changeZoom(1.3));
byId("zoom-out").addEventListener("click", () => changeZoom(1 / 1.3));
byId("fit").addEventListener("click", () => changeZoom(0));
byId("undo").addEventListener("click", undo);
byId("remove").addEventListener("click", removeBox);
byId("difficult").addEventListener("change", (event) => {
  const checked = event.target.checked;
  edit((boxes) => { boxes[state.selected].difficult = checked; });
});
surface.addEventListener("pointerdown", beginGesture);
surface.addEventListener("pointermove", updateGesture);
surface.addEventListener("pointerup", endGesture);
surface.addEventListener("lostpointercapture", () => {
  if (!state.gesture) return;
  state.gesture = null;
  renderOverlays();
});
new ResizeObserver(() => layoutPhoto()).observe(viewport);
window.addEventListener("beforeunload", (event) => {
  if (!state.dirty) return;
  event.preventDefault();
  event.returnValue = "";
});
document.addEventListener("keydown", (event) => {
  if (dialog.open || state.busy || !state.photo || event.target.matches("input, textarea")) return;
  const key = event.key.toLowerCase();
  if ((event.ctrlKey || event.metaKey) && (key === "s" || key === "z")) {
    event.preventDefault();
    if (key === "z") undo();
    else if (state.dirty || state.photo.revision === null) run(savePhoto);
    return;
  }
  if (event.ctrlKey || event.metaKey || event.altKey || state.gesture) return;
  if (key === "arrowleft" || key === "arrowright") {
    event.preventDefault();
    navigate(state.index + (key === "arrowleft" ? -1 : 1));
  } else if (key === "delete" || key === "backspace") {
    event.preventDefault();
    removeBox();
  } else if (key === "escape") {
    selectBox(-1);
  } else if (key === "b" || key === "v") {
    setTool(key === "b" ? "draw" : "select");
  } else if (/^[1-5]$/.test(key)) {
    chooseClass(standardClasses[Number(key) - 1].name);
  }
});

renderInspector();
run(async () => {
  const session = await request("/api/session");
  state.token = session.token;
  if (session.data) await showDataset(session.data);
  else setStatus("Open a folder to begin.");
});
