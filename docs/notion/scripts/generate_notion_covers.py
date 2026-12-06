"""Capture demo screens and assemble the five Transfer Lens Notion covers."""

import argparse
import json
import os
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps


PROJECT = Path(__file__).resolve().parents[3]
ASSETS = PROJECT / "docs/notion/assets"
SHOTS = ASSETS / "screenshots"
SIZE = (1500, 600)

CAPTURE = r"""
const { chromium } = require(process.argv[1]);
const { browserPath, app, output } = JSON.parse(process.argv[2]);
const path = require("node:path");
const { randomInt } = require("node:crypto");
(async () => {
  const browser = await chromium.launch({ executablePath: browserPath, headless: true });
  try {
    const phone = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2 });
    await phone.goto(app);
    const button = (page, name) => page.getByRole("button", { name });
    async function snapshot(page, name, anchor, offset) {
      await page.locator(anchor).first().waitFor();
      await page.evaluate(async ({ anchor, offset }) => {
        await document.fonts.ready;
        const target = document.querySelector(anchor);
        if (target) window.scrollBy(0, target.getBoundingClientRect().top - offset);
      }, { anchor, offset });
      await page.screenshot({ path: path.join(output, name + ".png"), animations: "disabled" });
    }
    async function transfer(name, useFreshRecipient = false) {
      await button(phone, name).click();
      if (useFreshRecipient) {
        await phone.getByLabel("Tài khoản người nhận").fill("000000" + randomInt(100000, 999999));
      }
      await button(phone, /^Kiểm tra giao dịch$/).click();
    }
    await transfer(/Giả danh công an/, true);
    await phone.getByRole("heading", { name: "Rủi ro cao" }).waitFor();
    await phone.getByText(/Sinh trắc học.*Mô phỏng/i).first().waitFor();
    await snapshot(phone, "user_app_high_risk", "section[aria-label='Ví mô phỏng']", 12);
    await transfer(/Tài khoản chặn cứng A05/);
    await phone.getByRole("heading", { name: "Đã chặn giao dịch" }).waitFor();
    await snapshot(phone, "user_app_hard_block", "section[aria-label='Ví mô phỏng']", 12);
    await transfer(/Lệch tên người nhận/);
    await phone.getByText(/Cần kiểm tra|Cần xác minh/).first().waitFor();
    await snapshot(phone, "user_app_soft_warning", "section[aria-label='Ví mô phỏng']", 12);
    await button(phone, /Tin nhắn giả shipper/).click();
    await button(phone, /Phân tích tin nhắn/).click();
    await phone.getByText(/\[PHONE\]/).first().waitFor();
    await snapshot(phone, "user_app_scam_checker", "section[aria-label='Ví mô phỏng']", 12);

    const desktop = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
    await desktop.goto(app);
    await button(desktop, /^Risk Ops$/).click();
    const highCase = button(desktop, /26\.200\.000/).first();
    await highCase.click();
    await button(desktop, "Đề xuất chặn cứng").click();
    await desktop.getByLabel("Vai trò mô phỏng").selectOption({ label: "Giám sát viên" });
    await button(desktop, "Duyệt chặn cứng").click();
    await button(desktop, "Tạo mã bàn giao tra soát").waitFor();
    await snapshot(desktop, "risk_ops_queue", "main", 0);
    await desktop.getByLabel("Vai trò mô phỏng").selectOption({ label: "Chuyên viên" });
    await button(desktop, /Kho kịch bản/).click();
    await desktop.getByLabel("Mã mẫu").fill("PAT-DEMO-COVER");
    await desktop.getByLabel("Tiêu đề").fill("Mẫu kiểm thử kho kịch bản");
    await desktop.getByLabel("Cụm từ nhận diện").fill("phí đối chiếu tem hoa sen");
    await desktop.getByLabel("Mô tả").fill("Mẫu tổng hợp dùng để trình diễn cách cập nhật kho.");
    await snapshot(desktop, "risk_ops_rag_kb", "main", 0);
    await button(desktop, /^Dashboard$/).click();
    await desktop.getByText("100 ca giả lập · 4 cấu hình").waitFor();
    await desktop.getByText(/189,64/).first().waitFor();
    await snapshot(desktop, "kpi_dashboard", ".analytics-grid", 33);
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""


def capture_screens(app, playwright, browser):
    SHOTS.mkdir(parents=True, exist_ok=True)
    args = json.dumps({"browserPath": str(browser), "app": app, "output": str(SHOTS)})
    subprocess.run(["node", "-e", CAPTURE, str(playwright), args], check=True)


def background():
    image = Image.new("RGB", SIZE)
    draw = ImageDraw.Draw(image)
    for y in range(SIZE[1]):
        t = y / SIZE[1]
        draw.line((0, y, SIZE[0], y), fill=(int(15 + t * 2), int(23 + t * 3), int(42 - t * 3)))
    draw.line((50, 565, 1450, 565), fill="#26334A", width=2)
    return image


def device(canvas, name, rect, radius=20, clip=None):
    x, y, w, h = rect
    image = Image.open(name).convert("RGB")
    if clip:
        image = image.crop(tuple(round(f * d) for f, d in zip(clip, image.size * 2)))
    fitted = ImageOps.contain(image, (w - 10, h - 10), Image.Resampling.LANCZOS)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((x + 5, y + 10, x + w + 5, y + h + 10), radius, fill="#080D19")
    draw.rounded_rectangle((x, y, x + w, y + h), radius, fill="#344359")
    mask = Image.new("L", fitted.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, fitted.width - 1, fitted.height - 1), 10, fill=255)
    canvas.paste(fitted, (x + (w - fitted.width) // 2, y + (h - fitted.height) // 2), mask)


def chart_cover(name, source):
    canvas = background()
    device(canvas, source, (145, 56, 1210, 489), 22)
    canvas.save(ASSETS / name, optimize=True)


def architecture_cover():
    canvas = background()
    draw = ImageDraw.Draw(canvas)
    font_dir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    title = ImageFont.truetype(str(font_dir / "segoeuib.ttf"), 30)
    regular = ImageFont.truetype(str(font_dir / "segoeui.ttf"), 19)
    bold = ImageFont.truetype(str(font_dir / "segoeuib.ttf"), 24)
    draw.text((104, 125), "Kiến trúc Transfer Lens", font=title, fill="#F8FAFC")
    nodes = [
        ("Tầng 1", "Giao dịch và danh sách theo dõi", "Chặn theo quy tắc"),
        ("Local SLM + RAG", "Phân tích tin nhắn cục bộ", "Trả quyết định cho ví"),
        ("Tóm tắt chạy nền", "Dành cho ca rủi ro cao", "Hỗ trợ Risk Ops"),
    ]
    for index, (label, first, second) in enumerate(nodes):
        left = 104 + index * 455
        draw.rounded_rectangle((left, 220, left + 382, 440), 18, fill="#17263A", outline="#36516B", width=2)
        draw.text((left + 26, 255), label, font=bold, fill="#83D4C7")
        draw.text((left + 26, 322), first, font=regular, fill="#F1F5F9")
        draw.text((left + 26, 358), second, font=regular, fill="#B9CBDD")
        if index < len(nodes) - 1:
            draw.line((left + 390, 330, left + 441, 330), fill="#83D4C7", width=3)
            draw.polygon([(left + 439, 323), (left + 449, 330), (left + 439, 337)], fill="#83D4C7")
    canvas.save(ASSETS / "cover_02_prd_architecture.png", optimize=True)


def render_covers():
    ASSETS.mkdir(parents=True, exist_ok=True)
    main = background()
    device(main, SHOTS / "user_app_high_risk.png", (77, 40, 248, 522))
    device(main, SHOTS / "risk_ops_queue.png", (348, 62, 1071, 479), clip=(0.02, 0.07, 0.98, 0.84))
    main.save(ASSETS / "cover_main_1500x600.png", optimize=True)

    flow = background()
    draw = ImageDraw.Draw(flow)
    font_dir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    title = ImageFont.truetype(str(font_dir / "segoeuib.ttf"), 31)
    regular = ImageFont.truetype(str(font_dir / "segoeui.ttf"), 19)
    draw.text((72, 41), "Từ cảnh báo đến hồ sơ Risk Ops", font=title, fill="#F8FAFC")
    draw.text((72, 89), "Người gửi xem lý do cảnh báo. Chuyên viên rà soát hồ sơ và đề xuất xử lý.",
              font=regular, fill="#B9CBDD")
    device(flow, SHOTS / "user_app_high_risk.png", (70, 126, 221, 424))
    device(flow, SHOTS / "risk_ops_queue.png", (312, 134, 1112, 416),
           clip=(0.027, 0.12, 0.975, 0.83))
    flow.save(ASSETS / "product_flow.png", optimize=True)
    chart_cover("cover_01_discovery.png", PROJECT / "outputs/eda/02_static_rule_gap.png")
    architecture_cover()

    ux = background()
    device(ux, SHOTS / "user_app_soft_warning.png", (70, 42, 240, 515))
    device(ux, SHOTS / "user_app_hard_block.png", (329, 42, 240, 515))
    device(ux, SHOTS / "risk_ops_queue.png", (595, 77, 835, 453), clip=(0.02, 0.07, 0.98, 0.84))
    ux.save(ASSETS / "cover_03_ux_demo.png", optimize=True)
    chart_cover("cover_04_eval_economics.png", PROJECT / "outputs/eval/architecture_comparison.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--app", default="http://127.0.0.1:3016")
    parser.add_argument("--playwright", type=Path)
    parser.add_argument("--browser", type=Path)
    options = parser.parse_args()
    if options.capture:
        if not options.playwright or not options.browser:
            parser.error("--capture requires --playwright and --browser")
        capture_screens(options.app, options.playwright.resolve(), options.browser.resolve())
    render_covers()
