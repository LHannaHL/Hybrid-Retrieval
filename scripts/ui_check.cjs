// Optional browser acceptance check; requires Playwright and Microsoft Edge.
const {chromium}=require('playwright');
const path=require('path');
(async()=>{
 const browser=await chromium.launch({channel:'msedge',headless:true});
 try {
  const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:1});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto('http://127.0.0.1:7860',{waitUntil:'networkidle'});
  await page.getByRole('textbox',{name:'查找知识',exact:true}).fill('AVL 树旋转');
  await page.getByRole('button',{name:'搜索资料',exact:true}).click();
  await page.locator('.result-card').first().waitFor({timeout:60000});
  console.log('cards',await page.locator('.result-card').count(),'first',await page.locator('.result-card h3').first().innerText());
  await page.locator('.excerpt summary').first().click();
  if(await page.locator('.excerpt').first().getAttribute('open')===null) throw Error('片段未展开');
  const url=await page.locator('.result-card h3 a').first().getAttribute('href');
  if(url!=='https://www.hello-algo.com/chapter_tree/avl_tree/') throw Error('原文链接错误');
  await page.screenshot({path:path.join(__dirname,'../logs/ui-desktop.png'),fullPage:false});
  await page.getByRole('button',{name:'合并集合并判断是否同组',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('.result-card h3')?.textContent.includes('并查集'));
  console.log('example-first',await page.locator('.result-card h3').first().innerText());
  await page.setViewportSize({width:390,height:844});
  await page.screenshot({path:path.join(__dirname,'../logs/ui-mobile.png'),fullPage:false});
  if(await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth)) throw Error('移动视口横向溢出');
  if(errors.length) throw Error(JSON.stringify(errors));
  console.log('通过：网页搜索、示例按钮、片段展开、原文链接、移动视口、无页面异常。');
 } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exit(1)});
