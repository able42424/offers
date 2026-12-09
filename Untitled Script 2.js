// Variables used by Scriptable.
// These must be at the very top of the file. Do not edit.
// icon-color: light-gray; icon-glyph: sf:wand.and.stars;
// Расписание — Тоноян Авэт Артурович (8З)
// Scriptable: виджет (small / medium / large) + таблица в приложении

const SCHEDULE = {
  1: [ // Понедельник
    ["08:30", "09:10", "Разговоры о важном (гр. 6-9 8З)"],
    ["09:30", "10:15", "Алгебра"],
    ["10:30", "11:10", "Английский язык"],
    ["11:30", "12:15", "Геометрия"],
    ["12:30", "13:15", "Химия (КР)"],
    ["13:30", "14:10", "Литература"],
    ["14:30", "15:15", "История"],
  ],
  2: [ // Вторник
    ["08:30", "09:10", "Русский язык"],
    ["09:30", "10:15", "Литература"],
    ["10:30", "11:10", "Физика"],
    ["11:30", "12:15", "Биология"],
    ["12:30", "13:15", "География"],
    ["13:30", "14:10", "Физическая культура"],
    ["14:30", "15:15", "Английский язык"],
    ["15:30", "16:15", "Группа 8 Е,З (Арифулина А.А.)"],
  ],
  3: [ // Среда
    ["08:30", "09:10", "Английский язык"],
    ["09:30", "10:15", "Вероятность и статистика"],
    ["10:30", "11:10", "Финансовая грамотность"],
    ["11:30", "12:15", "Физическая культура"],
    ["12:30", "13:15", "Геометрия"],
    ["13:30", "14:10", "Информатика"],
    ["14:30", "15:15", "Русский язык"],
  ],
  4: [ // Четверг
    ["08:30", "09:10", "Биология"],
    ["09:30", "10:15", "Геометрия"],
    ["10:30", "11:10", "Труд (технология)"],
    ["11:30", "12:15", "Алгебра"],
    ["12:30", "13:15", "История"],
    ["13:30", "14:10", "География"],
    ["14:30", "15:15", "Физика"],
    ["15:30", "16:15", "Россия — мои горизонты (8З)"],
  ],
  5: [ // Пятница
    ["08:30", "09:10", "Русский язык"],
    ["09:30", "10:15", "История"],
    ["10:30", "11:10", "Алгебра"],
    ["11:30", "12:15", "Лингвистический практикум"],
    ["12:30", "13:15", "Химия"],
    ["13:30", "14:10", "Основы безопасности и защиты Родины"],
  ],
  6: [], // Суббота
  0: [], // Воскресенье
};

// Фон: чёрный. Для серого замените на "#2c2c2e"
const BG = new Color("#000000");
const WHITE = Color.white();
const WHITE_DIM = new Color("#ffffff", 0.45);

// ---------- «ПРОЗРАЧНЫЙ» ФОН ----------
// В Scriptable нет настоящей прозрачности. Фон имитируется: из скриншота
// ваших обоев вырезается кусок, который лежит под виджетом.
const DIM = 0;        // затемнение поверх обоев: 0 … 0.6 (для читаемости текста)
const OFFSET_X = 0;   // подгонка вручную в пикселях, если виджет не «слился»
const OFFSET_Y = 0;

// Координаты в пикселях скриншота. Проверены по размеру вашего экрана 1170×2532.
const PHONES = {
  2532: { small: 474, medium: 1014, large: 1062, left: 78, right: 618, top: 231, middle: 819, bottom: 1407 },
};

const fm = FileManager.local();
const bgPath = (fam) => fm.joinPath(fm.documentsDirectory(), "schedule_bg_" + fam + ".png");

async function choose(title, options) {
  const a = new Alert();
  a.title = title;
  for (const o of options) a.addAction(o);
  a.addCancelAction("Отмена");
  return await a.presentSheet();
}

async function setupBackground() {
  const fams = ["small", "medium", "large"];
  const fi = await choose("Размер виджета", ["Small", "Medium", "Large"]);
  if (fi < 0) return;
  const fam = fams[fi];

  const posList = fam === "small"
    ? ["Сверху слева", "Сверху справа", "По центру слева", "По центру справа", "Снизу слева", "Снизу справа"]
    : fam === "medium" ? ["Сверху", "По центру", "Снизу"] : ["Сверху", "Снизу"];
  const pi = await choose("Где стоит виджет", posList);
  if (pi < 0) return;

  const note = new Alert();
  note.title = "Скриншот обоев";
  note.message = "Нужен скриншот главного экрана БЕЗ иконок и виджетов под местом виджета (удобно: зажмите экран, пролистайте до пустой страницы и сделайте скриншот). Затем выберите его.";
  note.addAction("Выбрать скриншот");
  note.addCancelAction("Отмена");
  if ((await note.present()) < 0) return;

  let img;
  try { img = await Photos.fromLibrary(); } catch (e) { return; }
  if (!img) return;

  const p = PHONES[Math.round(img.size.height)];
  if (!p) {
    const m = new Alert();
    m.title = "Размер не поддерживается";
    m.message = "Размер скриншота: " + Math.round(img.size.width) + "×" + Math.round(img.size.height) +
      ". Для него нет проверенных координат. Нужен скриншот экрана 1170×2532.";
    m.addAction("OK");
    await m.present();
    return;
  }

  let col = 0, row = 0;
  if (fam === "small") { col = pi % 2; row = Math.floor(pi / 2); }
  else if (fam === "medium") { row = pi; }
  else { row = pi; }                       // large: 0 — сверху, 1 — снизу
  const x = (col === 0 ? p.left : p.right) + OFFSET_X;
  const rows = fam === "large" ? [p.top, p.middle] : [p.top, p.middle, p.bottom];
  const y = rows[row] + OFFSET_Y;
  const w = fam === "small" ? p.small : p.medium;
  const h = fam === "large" ? p.large : p.small;

  const dc = new DrawContext();
  dc.size = new Size(w, h);
  dc.respectScreenScale = false;
  dc.drawImageAtPoint(img, new Point(-x, -y));
  if (DIM > 0) {
    dc.setFillColor(new Color("#000000", DIM));
    dc.fillRect(new Rect(0, 0, w, h));
  }
  fm.writeImage(bgPath(fam), dc.getImage());

  const ok = new Alert();
  ok.title = "Фон сохранён";
  ok.message = "Для виджета " + fam + ". Если края не совпали с обоями, поправьте OFFSET_X / OFFSET_Y в начале скрипта и повторите.";
  ok.addAction("OK");
  await ok.present();
}

const DAY_NAMES = ["Воскресенье", "Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота"];

const toMin = (t) => {
  const [h, m] = t.split(":").map(Number);
  return h * 60 + m;
};

// Какой день показывать: сегодня (если уроки ещё не закончились) или ближайший учебный
function pickDay(now) {
  const nowMin = now.getHours() * 60 + now.getMinutes();
  for (let i = 0; i < 8; i++) {
    const d = new Date(now.getTime() + i * 86400000);
    const lessons = SCHEDULE[d.getDay()] || [];
    if (!lessons.length) continue;
    if (i === 0 && nowMin >= toMin(lessons[lessons.length - 1][1])) continue;
    const label = i === 0 ? "Сегодня" : i === 1 ? "Завтра" : DAY_NAMES[d.getDay()];
    return { lessons, label, offset: i, dayName: DAY_NAMES[d.getDay()] };
  }
  return { lessons: [], label: "Нет уроков", offset: 0, dayName: "" };
}

function buildWidget() {
  const now = new Date();
  const nowMin = now.getHours() * 60 + now.getMinutes();
  const { lessons, label, offset, dayName } = pickDay(now);
  const family = config.widgetFamily || "medium";

  const w = new ListWidget();
  const bgf = bgPath(family);
  if (fm.fileExists(bgf)) w.backgroundImage = fm.readImage(bgf);
  else w.backgroundColor = BG;
  const dense = family === "medium" && lessons.length > 6;
  if (dense) w.setPadding(8, 14, 6, 14);
  else w.setPadding(12, 14, 12, 14);

  const title = w.addText(offset <= 1 ? `${label} · ${dayName}` : label);
  title.font = Font.boldSystemFont(family === "small" ? 13 : dense ? 12 : 15);
  title.textColor = WHITE;
  w.addSpacer(dense ? 1 : 4);

  if (!lessons.length) {
    const t = w.addText("Уроков нет 🎉");
    t.textColor = Color.white();
    return w;
  }

  // Определяем текущий / следующий урок
  let idx = -1;
  if (offset === 0) {
    idx = lessons.findIndex((l) => nowMin < toMin(l[1]));
  }

  let list = lessons.map((l, i) => ({ l, i }));
  const max = family === "small" ? 4 : family === "medium" ? 9 : 12;
  if (list.length > max) {
    const from = Math.min(Math.max(idx, 0), list.length - max);
    list = list.slice(from, from + max);
  }

  const fs = family === "small" ? 11 : lessons.length <= 6 ? 12 : lessons.length === 7 ? 11 : 10;
  for (const { l, i } of list) {
    const [s, e, name] = l;
    const isCurrent = offset === 0 && nowMin >= toMin(s) && nowMin < toMin(e);
    const isPast = offset === 0 && nowMin >= toMin(e);

    const row = w.addStack();
    row.centerAlignContent();

    if (family !== "small") {
      const tm = row.addText(`${s}–${e}`);
      tm.font = Font.regularMonospacedSystemFont(fs - 1);
      tm.textColor = isPast ? WHITE_DIM : WHITE;
      row.addSpacer(8);
    } else {
      const tm = row.addText(s);
      tm.font = Font.regularMonospacedSystemFont(fs - 1);
      tm.textColor = isPast ? WHITE_DIM : WHITE;
      row.addSpacer(5);
    }

    const nm = row.addText(name);
    nm.font = isCurrent ? Font.boldSystemFont(fs) : Font.systemFont(fs);
    nm.textColor = isPast ? WHITE_DIM : WHITE;
    nm.lineLimit = 1;
    nm.minimumScaleFactor = 0.7;
    w.addSpacer(dense ? 1 : 3);
  }

  w.refreshAfterDate = new Date(Date.now() + 5 * 60 * 1000);
  return w;
}

async function showTable() {
  const table = new UITable();
  table.showSeparators = true;
  table.backgroundColor = BG;
  const todayIdx = new Date().getDay();

  for (const d of [1, 2, 3, 4, 5, 6]) {
    const head = new UITableRow();
    head.isHeader = true;
    head.backgroundColor = new Color("#1c1c1e");
    const c = head.addText(DAY_NAMES[d] + (d === todayIdx ? " (сегодня)" : ""));
    c.titleColor = Color.white();
    table.addRow(head);

    if (!SCHEDULE[d].length) {
      const r = new UITableRow();
      r.backgroundColor = BG;
      const z = r.addText("Уроков нет");
      z.titleColor = WHITE;
      table.addRow(r);
    }
    for (const [s, e, name] of SCHEDULE[d]) {
      const r = new UITableRow();
      r.backgroundColor = BG;
      const t = r.addText(`${s}–${e}`);
      t.titleColor = WHITE;
      t.widthWeight = 30;
      t.titleFont = Font.regularMonospacedSystemFont(13);
      const n = r.addText(name);
      n.titleColor = WHITE;
      n.widthWeight = 70;
      table.addRow(r);
    }
  }
  await table.present(false);
}

if (config.runsInWidget) {
  Script.setWidget(buildWidget());
} else {
  const i = await choose("Расписание", ["Открыть расписание", "Настроить прозрачный фон", "Вернуть чёрный фон"]);
  if (i === 0) {
    await showTable();
    const w = buildWidget();
    await w.presentMedium();
  } else if (i === 1) {
    await setupBackground();
  } else if (i === 2) {
    for (const f of ["small", "medium", "large"]) {
      if (fm.fileExists(bgPath(f))) fm.remove(bgPath(f));
    }
  }
}
Script.complete();