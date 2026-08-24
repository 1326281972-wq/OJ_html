/* OJ_html 前端浏览器端到端验证脚本
 * 依赖：全局 @playwright/cli（含 playwright 库）。
 * 运行：node scripts/e2e_browser.js
 * 前置：后端(8000) + 评测 daemon 已启动，seed 已建库（demo_user / demo123）。
 * 覆盖：登录 → 题库 → 题目详情 → 运行样例 → 正确提交(accepted) →
 *      错误提交(wrong_answer + 错误原因) → 提交历史 → 提交详情弹窗。
 * 截图输出到 scripts/e2e-shots/。
 */
const path = require('path');
const fs = require('fs');
const { chromium } = require(path.join(process.env.APPDATA, 'npm/node_modules/@playwright/cli/node_modules/playwright'));

const BASE = 'http://localhost:8000';
const SHOT_DIR = path.join(__dirname, 'e2e-shots');
const MSEDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';

let passed = 0, failed = 0;
function ok(name, cond, extra) {
  if (cond) { passed++; console.log('  PASS  ' + name); }
  else { failed++; console.log('  FAIL  ' + name + (extra ? '  => ' + extra : '')); }
}

(async () => {
  fs.mkdirSync(SHOT_DIR, { recursive: true });
  const browser = await chromium.launch({ executablePath: MSEDGE, headless: true });
  const ctx = await browser.newContext({ locale: 'zh-CN' });
  const page = await ctx.newPage();
  page.setDefaultTimeout(20000);
  const shot = n => page.screenshot({ path: path.join(SHOT_DIR, n) });

  console.log('[1] 打开首页（未登录应显示登录页）');
  await page.goto(BASE, { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('#view-login.active', { timeout: 8000 });
  ok('登录页默认显示', await page.isVisible('#form-login'));
  ok('登录页含演示账号提示', (await page.textContent('.login-hint')).includes('demo_user'));
  await shot('01-login.png');

  console.log('[2] 登录 demo_user / demo123');
  await page.fill('#li-user', 'demo_user');
  await page.fill('#li-pass', 'demo123');
  await page.click('#form-login .btn-primary');
  await page.waitForSelector('#view-problems.active', { timeout: 8000 });
  ok('登录后进入题库', true);
  const ub = await page.textContent('#userbox');
  ok('右上角显示用户', /demo_user|Demo/i.test(ub), ub.slice(0, 40));

  console.log('[3] 题库列表');
  await page.waitForFunction(() => document.querySelectorAll('#probs-body tr').length > 0, null, { timeout: 8000 });
  const total = await page.textContent('#probs-pager');
  ok('题库 total=21', total.includes('21'));
  const firstRow = await page.textContent('#probs-body tr');
  ok('首题为 1001 A+B Problem', firstRow.includes('1001') && firstRow.includes('A+B'));
  await shot('02-problems.png');

  console.log('[4] 打开 1001 题目详情');
  await page.click('#probs-body tr');
  await page.waitForSelector('#view-problem.active', { timeout: 8000 });
  const title = await page.textContent('#pd-title');
  ok('详情标题 1001', title.includes('1001'));
  ok('代码区有默认 A+B 代码', (await page.inputValue('#code')).includes('a + b'));
  await shot('03-problem.png');

  console.log('[5] 运行样例');
  await page.click('#btn-run');
  await page.waitForSelector('#result-panel:not([style*="display: none"])', { timeout: 15000 });
  await page.waitForFunction(() => document.getElementById('rp-title').textContent.includes('运行结果'), null, { timeout: 15000 });
  const runOut = await page.textContent('#rp-body');
  ok('运行样例输出 3', runOut.trim() === '3', JSON.stringify(runOut.trim()));
  await shot('04-run-sample.png');

  console.log('[6] 提交默认正确代码（应 accepted）');
  await page.click('#btn-submit');
  await page.waitForFunction(() => {
    const t = document.getElementById('rp-title').textContent;
    return t.includes('通过') || t.includes('答案错误');
  }, null, { timeout: 60000 });
  await page.waitForTimeout(800);
  const rpTitle = await page.textContent('#rp-title');
  const rpBody = await page.textContent('#rp-body');
  ok('正确代码 → accepted', rpTitle.includes('通过'), rpTitle);
  ok('显示全部测试点通过', rpBody.includes('全部通过'), rpBody.slice(0, 60));
  await shot('05-accepted.png');

  console.log('[7] 填错误代码并提交（应 wrong_answer + 错误原因）');
  const WA_CODE = '#include <cstdio>\nint main() {\n    int a, b;\n    scanf("%d%d", &a, &b);\n    printf("%d\\n", a - b);\n    return 0;\n}\n';
  await page.fill('#code', WA_CODE);
  await page.waitForTimeout(300);
  const codeVal = await page.inputValue('#code');
  ok('错误代码已写入编辑器', codeVal.includes('a - b'), JSON.stringify(codeVal.slice(0, 60)));
  // 等编辑器状态回到空闲再提交
  await page.waitForFunction(() => document.getElementById('editor-status').textContent.includes('就绪') ||
                                        document.getElementById('editor-status').textContent.includes('已保存'), null, { timeout: 10000 }).catch(() => {});
  // 等待 rp-title 发生变化（新提交 finalize 后必变），再核对结果
  const titleBefore = await page.textContent('#rp-title'); // 提交前值："通过"
  await page.click('#btn-submit');
  await page.waitForFunction(prev => {
    const t = document.getElementById('rp-title').textContent;
    return t !== prev && (t.includes('答案错误') || t.includes('通过'));
  }, titleBefore, { timeout: 60000 });
  await page.waitForTimeout(800);
  const waTitle = await page.textContent('#rp-title');
  const waBody = await page.textContent('#rp-body');
  ok('错误代码 → 答案错误', waTitle.includes('答案错误'), waTitle);
  ok('给出错误原因(wrong answer)', waBody.includes('wrong answer'), waBody.slice(0, 100));
  await shot('06-wrong-answer.png');

  console.log('[8] 提交历史');
  await page.click('#nav-submissions');
  await page.waitForSelector('#view-submissions.active', { timeout: 8000 });
  await page.waitForFunction(() => {
    const t = (document.querySelector('#subs-body tr') || {}).textContent || '';
    return t.includes('答案错误') || t.includes('通过'); // 等第一行出终态
  }, null, { timeout: 15000 });
  const firstSub = await page.textContent('#subs-body tr');
  ok('最新提交为错误答案', firstSub.includes('答案错误'), firstSub.slice(0, 60));
  const rows = await page.$$eval('#subs-body tr', trs => trs.map(t => t.textContent));
  ok('历史含 accepted 记录', rows.some(r => r.includes('通过')));
  await shot('07-submissions.png');

  console.log('[9] 提交详情弹窗（第一行=最近错误提交）');
  await page.click('#subs-body tr');
  await page.waitForSelector('#modal.open', { timeout: 8000 });
  await page.waitForFunction(() => document.getElementById('modal-body').textContent.includes('答案错误'), null, { timeout: 10000 });
  const modalTxt = await page.textContent('#modal-body');
  ok('弹窗显示答案错误', modalTxt.includes('答案错误'), modalTxt.slice(0, 80));
  ok('弹窗含运行信息', modalTxt.includes('运行信息'));
  ok('弹窗含错误原因', modalTxt.includes('wrong answer'), modalTxt.slice(0, 120));
  await shot('08-submission-detail.png');

  await browser.close();
  console.log('\n===== 结果: ' + passed + ' 通过, ' + failed + ' 失败 =====');
  process.exit(failed ? 1 : 0);
})().catch(e => { console.error('脚本异常:', e.message); process.exit(2); });
