/* Create the editable Tín Hiệu prototype on a new Figma Design page. */
async function buildTinHieuPrototype() {
  const C = {
    canvas: "#EFF3F5", surface: "#FFFFFF", subtle: "#F5F8F9", ink: "#122731",
    muted: "#4E6370", line: "#D6E0E4", teal: "#006A61", tealSoft: "#E4F3EF",
    low: "#216348", lowSoft: "#E7F4EB", medium: "#79500C", mediumSoft: "#FFF1D5",
    high: "#962D38", highSoft: "#FCECEE", baseline: "#586D7C", promptBaseline: "#35728E", local: "#087A6A", promptRefined: "#7C5231",
  };
  let family = "Be Vietnam Pro";
  try {
    await Promise.all(["Regular", "Bold"].map(style => figma.loadFontAsync({ family, style })));
  } catch (error) {
    family = "Inter";
    await Promise.all(["Regular", "Bold"].map(style => figma.loadFontAsync({ family, style })));
  }
  const page = figma.createPage();
  page.name = "Tín Hiệu · Prototype";
  await figma.setCurrentPageAsync(page);
  const deferred = [];
  const frames = {};
  const rgb = hex => {
    const n = Number.parseInt(hex.slice(1), 16);
    return { r: ((n >> 16) & 255) / 255, g: ((n >> 8) & 255) / 255, b: (n & 255) / 255 };
  };
  const paint = hex => [{ type: "SOLID", color: rgb(hex) }];
  function place(parent, node, x, y) {
    parent.appendChild(node);
    node.x = x;
    node.y = y;
    return node;
  }
  function box(parent, name, x, y, w, h, color, border = null, radius = 0) {
    const node = figma.createFrame();
    node.name = name;
    node.resize(w, h);
    node.fills = color ? paint(color) : [];
    node.strokes = border ? paint(border) : [];
    node.cornerRadius = radius;
    node.clipsContent = false;
    return place(parent, node, x, y);
  }
  function text(parent, x, y, w, value, opts = {}) {
    const node = figma.createText();
    node.name = value.slice(0, 74);
    node.fontName = { family, style: opts.bold ? "Bold" : "Regular" };
    node.fontSize = opts.size || 14;
    node.lineHeight = { unit: "PIXELS", value: Math.round(node.fontSize * (opts.dense ? 1.25 : 1.45)) };
    node.fills = paint(opts.color || C.ink);
    node.characters = value;
    node.resize(w, node.height);
    node.textAutoResize = "HEIGHT";
    if (opts.align) node.textAlignHorizontal = opts.align;
    return place(parent, node, x, y);
  }
  function line(parent, x, y, w) {
    box(parent, "Divider", x, y, w, 1, C.line);
  }
  function link(node, to, navigation = "NAVIGATE") {
    deferred.push([node, to, navigation]);
    return node;
  }
  function button(parent, label, x, y, width, style = "primary", target = null, height = 44) {
    const fill = style === "primary" ? C.teal : style === "disabled" ? C.subtle : C.surface;
    const ink = style === "primary" ? C.surface : style === "disabled" ? C.muted : C.teal;
    const node = box(parent, label, x, y, width, height, fill, style === "outline" ? C.line : null, 8);
    text(node, 8, Math.floor((height - 20) / 2), width - 16, label, { align: "CENTER", color: ink, bold: true, size: 13 });
    if (target) link(node, target);
    return node;
  }
  function icon(parent, x, y, tone, bg, path = "M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z M9 12l2 2 4-4") {
    const node = box(parent, "Biểu tượng", x, y, 34, 34, bg, null, 8);
    const svg = figma.createNodeFromSvg(`<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24"><path d="${path}" fill="none" stroke="${tone}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>`);
    place(node, svg, 7, 7);
  }
  function container(key, title, x, y, width, height) {
    const frame = box(page, title, x, y, width, height, width === 390 ? C.surface : C.canvas);
    frame.clipsContent = true;
    frames[key] = frame;
    return frame;
  }
  function wallet(root, checker = false) {
    icon(root, 20, 12, C.surface, C.teal);
    text(root, 65, 17, 260, "Ví Tín Hiệu", { size: 17, bold: true });
    line(root, 0, 59, 390);
    box(root, "Thanh chế độ", 20, 76, 350, 46, C.subtle, C.line, 8);
    button(root, "Chuyển tiền", 24, 80, 170, checker ? "link" : "outline", "transfer", 38);
    button(root, "Kiểm tra tin nhắn", 196, 80, 170, checker ? "outline" : "link", "checker", 38);
  }
  function field(root, label, value, y, height = 43) {
    text(root, 20, y, 350, label, { bold: true, size: 13 });
    const node = box(root, label, 20, y + 24, 350, height, C.surface, C.line, 8);
    text(node, 12, 10, 326, value, { size: 14 });
  }
  function result(root, label, copy, tone, tint) {
    const node = box(root, label, 20, 145, 350, 135, tint, null, 12);
    icon(node, 16, 13, tone, tint);
    text(node, 18, 51, 314, label, { size: 22, color: tone, bold: true });
    text(node, 18, 87, 314, copy, { size: 13, color: tone });
  }
  function quote(root, y, value) {
    const node = box(root, "Trích dẫn", 20, y, 350, 40, C.subtle, C.line, 6);
    text(node, 12, 9, 326, value, { size: 14 });
  }

  const transfer = container("transfer", "01 · Nhập lệnh chuyển tiền", 0, 0, 390, 844);
  wallet(transfer);
  text(transfer, 20, 147, 350, "Lệnh chuyển tiền", { bold: true, size: 22 });
  text(transfer, 20, 194, 350, "Số tiền", { bold: true, size: 13 });
  box(transfer, "Số tiền", 20, 220, 350, 60, C.subtle, C.line, 8);
  text(transfer, 34, 230, 310, "125.000 ₫", { bold: true, size: 29 });
  field(transfer, "Nội dung chuyển tiền", "Thanh toán hóa đơn đã đối chiếu.", 298, 70);
  field(transfer, "Tài khoản người nhận", "000000020001", 407);
  text(transfer, 20, 493, 350, "Hệ thống che thông tin cá nhân trước khi phân tích tin nhắn.", { color: C.muted, size: 12 });
  button(transfer, "Kiểm tra giao dịch", 20, 523, 350, "primary", "feedback");
  line(transfer, 20, 589, 350);
  text(transfer, 20, 605, 350, "Thử kịch bản cảnh báo", { bold: true, size: 15 });
  button(transfer, "Người nhận mới", 20, 639, 350, "outline", "medium");
  button(transfer, "Giả danh công an", 20, 695, 350, "outline", "high");

  const medium = container("medium", "02 · Cảnh báo mức Trung bình", 432, 0, 390, 844);
  wallet(medium);
  result(medium, "Cần kiểm tra", "Hệ thống phát hiện dấu hiệu cần kiểm tra.", C.medium, C.mediumSoft);
  text(medium, 20, 310, 350, "Tín hiệu Tầng 1", { bold: true, size: 15 });
  quote(medium, 342, "Người nhận mới · Điểm Tầng 1 vượt ngưỡng");
  text(medium, 20, 402, 350, "Xác minh người nhận qua kênh đáng tin cậy trước khi chuyển.", { size: 14 });
  button(medium, "Quay lại kiểm tra", 20, 481, 350, "primary", "transfer");
  button(medium, "Tiếp tục chuyển", 20, 536, 350, "outline", "feedback");
  button(medium, "Báo cảnh báo nhầm", 20, 591, 350, "link", "feedback");

  const high = container("high", "03 · Cảnh báo mức Cao", 864, 0, 390, 844);
  wallet(high);
  result(high, "Rủi ro cao", "Tin nhắn có dấu hiệu gây áp lực hoặc yêu cầu xác minh bất thường.", C.high, C.highSoft);
  text(high, 20, 300, 350, "Trích dẫn từ tin nhắn", { bold: true, size: 15 });
  quote(high, 327, "“công an”");
  quote(high, 375, "“xác minh”");
  button(high, "Xem hồ sơ tại Risk Ops", 20, 430, 350, "link", "case");
  button(high, "Hủy giao dịch", 20, 642, 350, "primary", "transfer");
  button(high, "Báo cảnh báo nhầm", 20, 698, 350, "link", "feedback");

  function confirmVariant(verified) {
    const component = figma.createComponent();
    component.name = `Đã xác minh=${verified ? "Có" : "Chưa"}`;
    component.resize(350, 124);
    component.fills = [];
    component.x = verified ? 394 : 0;
    component.y = -200;
    const check = box(component, "Tôi đã xác minh người nhận", 0, 0, 350, 57, verified ? C.tealSoft : C.subtle, C.line, 8);
    box(check, "Checkbox", 13, 16, 19, 19, verified ? C.teal : C.surface, verified ? null : C.muted, 4);
    if (verified) text(check, 14, 16, 17, "✓", { color: C.surface, bold: true, size: 12, align: "CENTER" });
    text(check, 43, 12, 294, "Tôi đã xác minh người nhận qua kênh đáng tin cậy.", { size: 13 });
    button(component, "Tiếp tục sau khi xác minh", 0, 72, 350, verified ? "outline" : "disabled", verified ? "feedback" : null);
    return { component, check };
  }
  const unchecked = confirmVariant(false);
  const checked = confirmVariant(true);
  const confirms = figma.combineAsVariants([unchecked.component, checked.component], page);
  confirms.name = "Step-up · Xác minh người nhận";
  confirms.x = 2250;
  confirms.y = 0;
  link(unchecked.check, checked.component, "CHANGE_TO");
  link(checked.check, unchecked.component, "CHANGE_TO");
  place(high, unchecked.component.createInstance(), 20, 499);

  const checker = container("checker", "04 · Kiểm tra tin nhắn", 1296, 0, 390, 844);
  wallet(checker, true);
  text(checker, 20, 145, 350, "Kiểm tra tin nhắn", { size: 22, bold: true });
  field(checker, "Tin nhắn cần kiểm tra", "Người tự xưng shipper đòi phí kích hoạt để giao đơn tôi chưa đặt.", 186, 72);
  const masked = box(checker, "Bản đã che thông tin cá nhân", 20, 306, 350, 120, C.subtle, C.line, 8);
  text(masked, 13, 13, 324, "Bản đã che thông tin cá nhân", { size: 14, bold: true });
  text(masked, 13, 44, 324, "Người tự xưng shipper đòi phí kích hoạt. Liên hệ [PHONE].", { size: 13, color: C.teal });
  quote(checker, 445, "“shipper” · “phí kích hoạt”");
  button(checker, "Xem hồ sơ tại Risk Ops", 20, 509, 350, "link", "case");
  button(checker, "Báo lừa đảo", 20, 570, 350, "primary", "feedback");
  button(checker, "Kiểm tra tin nhắn khác", 20, 625, 350, "outline", "checker");

  const feedback = container("feedback", "05 · Phản hồi và báo cáo", 1728, 0, 390, 844);
  wallet(feedback);
  result(feedback, "Đã chuyển tiền mô phỏng", "Phản hồi đã được lưu trong phiên mô phỏng.", C.low, C.lowSoft);
  quote(feedback, 305, "125.000 ₫ · Giao dịch mô phỏng");
  button(feedback, "Tạo giao dịch mới", 20, 387, 350, "primary", "transfer");
  button(feedback, "Kiểm tra tin nhắn khác", 20, 442, 350, "outline", "checker");

  function desktop(root, active, title, intro) {
    box(root, "Thanh điều hướng", 0, 0, 1440, 71, C.surface);
    line(root, 0, 70, 1440);
    icon(root, 40, 18, C.surface, C.teal);
    text(root, 86, 14, 240, "Tín Hiệu", { bold: true, size: 17 });
    text(root, 86, 39, 260, "Transfer Guard", { color: C.muted, size: 12 });
    for (const [index, label, dest] of [[0, "Mô phỏng", "transfer"], [1, "Risk Ops", "queue"], [2, "Dashboard", "dashboard"]]) {
      const tab = button(root, label, 538 + index * 125, 12, 116, "link", dest, 48);
      if (active === dest) box(tab, "Tab đang chọn", 0, 47, 116, 2, C.teal);
    }
    text(root, 1198, 26, 200, "Giả lập · Sẵn sàng", { color: C.teal, align: "RIGHT", size: 12, bold: true });
    text(root, 40, 105, 900, title, { bold: true, size: 31 });
    text(root, 40, 155, 900, intro, { color: C.muted, size: 15 });
  }
  function panel(root, title, x, y, width, height) {
    const node = box(root, title, x, y, width, height, C.surface, C.line, 12);
    text(node, 19, 15, width - 38, title, { bold: true, size: 18 });
    line(node, 0, 58, width);
    return node;
  }
  function queueRows(root, active) {
    const queuePanel = panel(root, "Hàng đợi hồ sơ", 40, 203, 404, 335);
    button(queuePanel, "Tất cả hồ sơ", 16, 73, 175, "outline", null, 40);
    button(queuePanel, "Tất cả mức", 201, 73, 185, "outline", null, 40);
    for (const [index, id, amount, label] of [
      [0, "TH-001", "18.000.000 ₫", "Chờ xử lý"],
      [1, "TH-002", "125.000 ₫", "Đã xác nhận"],
      [2, "TH-003", "250.000 ₫", "Cảnh báo nhầm"],
    ]) {
      const row = box(queuePanel, id, 0, 129 + index * 64, 404, 64, active && !index ? C.tealSoft : C.surface);
      icon(row, 16, 13, C.high, C.highSoft);
      text(row, 62, 13, 150, id, { size: 14, bold: true });
      text(row, 62, 35, 140, label, { size: 12, color: C.muted });
      text(row, 222, 17, 160, amount, { bold: true, align: "RIGHT" });
      line(row, 0, 63, 404);
      link(row, "case");
    }
  }
  function watchlist(root, y, confirmed) {
    const panelNode = panel(root, "Danh sách theo dõi", 40, y, 1360, confirmed ? 126 : 103);
    text(panelNode, 18, 68, 330, "Tài khoản", { color: C.muted, bold: true });
    text(panelNode, 464, 68, 330, "Nguồn", { color: C.muted, bold: true });
    text(panelNode, 930, 68, 330, "Hồ sơ", { color: C.muted, bold: true });
    if (confirmed) {
      text(panelNode, 18, 96, 340, "000000020003", { bold: true });
      text(panelNode, 464, 96, 340, "Risk Ops xác nhận");
      text(panelNode, 930, 96, 340, "TH-001");
    }
  }
  const queue = container("queue", "06 · Hàng đợi Risk Ops", 0, 925, 1440, 900);
  desktop(queue, "queue", "Risk Ops", "Rà soát bằng chứng, xử lý hồ sơ và cập nhật danh sách theo dõi.");
  queueRows(queue, false);
  const queueDetail = panel(queue, "Chi tiết hồ sơ", 466, 203, 934, 335);
  icon(queueDetail, 455, 120, C.teal, C.tealSoft);
  text(queueDetail, 155, 172, 632, "Chọn một hồ sơ để đọc tín hiệu và bằng chứng.", { align: "CENTER", color: C.muted, size: 15 });
  watchlist(queue, 562, false);

  const details = container("case", "07 · Chi tiết hồ sơ và Danh sách theo dõi", 1480, 925, 1440, 900);
  desktop(details, "queue", "Risk Ops", "Rà soát bằng chứng, xử lý hồ sơ và cập nhật danh sách theo dõi.");
  queueRows(details, true);
  const casePanel = panel(details, "TH-001", 466, 203, 934, 492);
  const metadata = box(casePanel, "Thông tin giao dịch", 20, 75, 894, 72, C.subtle, null, 8);
  for (const [index, label, val] of [[0, "Số tiền", "18.000.000 ₫"], [1, "Người nhận", "000000020003"], [2, "Điểm Tầng 1", "100/100"], [3, "Trạng thái", "Chờ xử lý"]]) {
    text(metadata, 14 + index * 221, 12, 178, label, { size: 13, color: C.muted });
    text(metadata, 14 + index * 221, 34, 178, val, { bold: true, size: 14 });
  }
  text(casePanel, 20, 166, 810, "Tín hiệu Tầng 1", { bold: true });
  text(casePanel, 20, 195, 850, "Điểm PaySim vượt ngưỡng · Người nhận mới · Tần suất giao dịch cao", { color: C.teal });
  line(casePanel, 20, 229, 894);
  text(casePanel, 20, 248, 810, "Bằng chứng Tầng 2", { bold: true });
  text(casePanel, 20, 277, 850, "Người nhắn tự xưng công an, yêu cầu chuyển tiền xác minh.\nHãy xác minh người gửi qua kênh chính thức.", { color: C.muted });
  box(casePanel, "Trích dẫn hồ sơ", 20, 328, 894, 42, C.subtle, C.line, 6);
  text(casePanel, 32, 338, 850, "“công an” · “xác minh”", { size: 14 });
  text(casePanel, 20, 386, 850, "Lịch sử người nhận · Chưa có giao dịch trước đó.", { size: 13, color: C.muted });
  button(casePanel, "Xác nhận & thêm Danh sách theo dõi", 20, 427, 245, "primary", "dashboard");
  button(casePanel, "Cảnh báo nhầm", 277, 427, 230, "outline", "queue");
  watchlist(details, 720, true);

  const dash = container("dashboard", "08 · Dashboard", 2960, 925, 1440, 900);
  desktop(dash, "dashboard", "Dashboard", "Theo dõi phiên mô phỏng và so sánh kết quả kiểm thử.");
  const live = panel(dash, "Chỉ số phiên mô phỏng", 40, 203, 1360, 163);
  const liveLabels = ["Giao dịch đã kiểm tra", "Hủy giao dịch rủi ro cao", "Báo cảnh báo nhầm", "Độ trễ P95", "Dùng phương án dự phòng", "Sinh trắc học mô phỏng"];
  liveLabels.forEach((label, index) => {
    text(live, 18 + index * 225, 78, 215, label, { size: 13, color: C.muted });
    text(live, 18 + index * 225, 104, 215, "—", { size: 25, bold: true });
  });
  const chart = panel(dash, "So sánh kết quả kiểm thử · 80 ca tiếng Việt", 40, 391, 830, 459);
  for (let i = 0; i < 5; i += 1) {
    const y = 110 + i * 66;
    line(chart, 59, y, 735);
    text(chart, 10, y - 8, 40, `${100 - i * 25}%`, { size: 11, color: C.muted, align: "RIGHT" });
  }
  const series = [[55.0, 95.0, 90.0, 100.0], [32.0, 36.0, 32.0, 32.0], [80.0, 50.0, 75.0, 75.0], [0.0, 37.5, 75.0, 87.5], [null, null, 100.0, 100.0]];
  const names = ["Phát hiện", "Báo nhầm", "Thiếu dữ kiện", "Chèn lệnh", "Trích dẫn"];
  series.forEach((group, index) => {
    group.forEach((score, barIndex) => {
      if (score) box(chart, `${names[index]} · ${score}%`, 79 + index * 143 + barIndex * 28, 374 - score * 2.64,
        23, score * 2.64, [C.baseline, C.local, C.promptBaseline, C.promptRefined][barIndex], null, 2);
    });
    text(chart, 70 + index * 143, 390, 119, names[index], { size: 12, color: C.muted, align: "CENTER" });
  });
  [["Rule-only", C.baseline], ["Local SLM + RAG", C.local], ["Baseline Prompt", C.promptBaseline], ["Refined Prompt", C.promptRefined]].forEach(([label, color], i) => {
    box(chart, label, 65 + i * 181, 79, 10, 10, color, null, 2);
    text(chart, 81 + i * 181, 74, 157, label, { size: 12, color: C.muted });
  });
  const issues = panel(dash, "Cập nhật kho kịch bản", 894, 391, 506, 251);
  ["E18 · MEDIUM → HIGH · PAT-PILOT-01", "E19 · MEDIUM → MEDIUM · PAT-PILOT-02", "E20 · MEDIUM → HIGH · PAT-PILOT-03"].forEach((row, i) => {
    text(issues, 18, 78 + i * 39, 458, row, { size: 14 });
    line(issues, 18, 109 + i * 39, 468);
  });
  const cost = panel(dash, "Chi phí và độ trễ ước tính", 894, 660, 506, 190);
  text(cost, 18, 72, 466, "Gọi mô hình cho mọi giao dịch · 404,62 USD", { size: 14, color: C.muted });
  text(cost, 18, 110, 466, "Hai tầng · 56,31 USD", { size: 14, color: C.teal, bold: true });
  text(cost, 18, 146, 466, "Ba tầng · 189,64 USD", { size: 12, color: C.muted });

  for (const [node, destination, navigation] of deferred) {
    const target = typeof destination === "string" ? frames[destination] : destination;
    await node.setReactionsAsync([{
      trigger: { type: "ON_CLICK" },
      actions: [navigation === "CHANGE_TO"
        ? { type: "NODE", destinationId: target.id, navigation, transition: null }
        : { type: "NODE", destinationId: target.id, navigation, transition: null, preserveScrollPosition: false }],
    }]);
  }
  page.flowStartingPoints = [
    { nodeId: transfer.id, name: "Ví điện tử · Luồng chuyển tiền" },
    { nodeId: queue.id, name: "Risk Ops · Hàng đợi hồ sơ" },
  ];
  page.selection = [transfer];
  figma.viewport.scrollAndZoomIntoView([transfer, high, feedback]);
  return { page: page.name, font: family, frames: Object.values(frames).map(node => ({ id: node.id, name: node.name })), interactions: deferred.length };
}

(async () => {
  try {
    const prototype = await buildTinHieuPrototype();
    figma.closePlugin(`Đã tạo ${prototype.frames.length} màn hình với ${prototype.interactions} tương tác.`);
  } catch (error) {
    console.error(error);
    figma.closePlugin(`Không thể tạo prototype. ${error.message}`);
  }
})();