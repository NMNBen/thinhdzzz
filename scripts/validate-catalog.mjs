import assert from 'node:assert/strict';
import { propositions, conclusions, initialRules, exclusions } from '../dist/data.js';
import { groups, articles, faqs } from '../dist/catalog.js';
import { readFile } from 'node:fs/promises';
const pythonSeed = JSON.parse(await readFile(new URL('../knowledge/catalog.json',import.meta.url),'utf8'));
assert.deepEqual(pythonSeed,{version:1,propositions,conclusions,rules:initialRules,exclusions,groups,articles,faqs},'Chạy npm run export-knowledge để cập nhật dữ liệu Python.');
const unique=(rows,label)=>assert.equal(new Set(rows.map(x=>x.id)).size,rows.length,`Trùng mã ${label}`);
unique([...propositions,...conclusions],'mệnh đề');unique(initialRules,'luật');unique(groups,'nhóm');unique(articles,'bài viết');
const atoms=new Set([...propositions,...conclusions].map(p=>p.id));
const observations=new Set(propositions.map(p=>p.id));
const outputs=new Set(conclusions.map(p=>p.id));
const groupIds=new Set(groups.map(g=>g.id));
for(const p of [...propositions,...conclusions]){assert.ok(p.title?.trim());assert.ok(groupIds.has(p.group),`Nhóm không hợp lệ: ${p.id}`);}
for(const rule of initialRules){assert.ok(rule.conditions.length,rule.id);assert.equal(new Set(rule.conditions).size,rule.conditions.length,rule.id);for(const id of rule.conditions)assert.ok(atoms.has(id),`${rule.id}: ${id}`);assert.ok(outputs.has(rule.conclusion),rule.id);assert.ok(!rule.conditions.includes(rule.conclusion),`Luật tự suy ra chính mình: ${rule.id}`);assert.ok(groupIds.has(rule.group),rule.id);}
const signatures=initialRules.map(r=>[...r.conditions].sort().join('&')+'->'+r.conclusion);assert.equal(new Set(signatures).size,signatures.length,'Trùng nội dung luật');
const reachable=new Set(observations);let changed=true;while(changed){changed=false;for(const r of initialRules)if(r.conditions.every(id=>reachable.has(id))&&!reachable.has(r.conclusion)){reachable.add(r.conclusion);changed=true;}}
for(const id of outputs)assert.ok(reachable.has(id),`Kết luận không thể đạt tới: ${id}`);
const covered=new Set(groups.flatMap(g=>g.questions));for(const id of observations)assert.ok(covered.has(id),`Dấu hiệu chưa được hỏi: ${id}`);
for(const g of groups){assert.ok(g.questions.length>=5,g.id);for(const id of g.questions)assert.ok(observations.has(id),`${g.id}: ${id}`);assert.ok(articles.some(a=>a.id===g.guide),`Thiếu bài liên quan: ${g.id}`);}
for(const a of articles){assert.ok(groupIds.has(a.group),a.id);assert.ok(a.steps.length>=4,a.id);for(const [title,text] of a.steps){assert.ok(title.length>5);assert.ok(text.length>25);}assert.ok(a.source?.url?.startsWith('https://'),`Thiếu nguồn: ${a.id}`);assert.ok(['support.microsoft.com','support.apple.com'].includes(new URL(a.source.url).hostname),a.id);}
assert.equal(new Set(faqs.map(([q])=>q)).size,faqs.length);

const atomById=Object.fromEntries([...propositions,...conclusions].map(p=>[p.id,p]));
// Bộ khung cố định áp dụng như nhau cho cả 12 nhóm (tests/test_catalog_frame.py kiểm tra lại phía Python).
const FRAME={checkDirections:4,minQuestions:7,maxQuestions:10,devices:['laptop','desktop'],ruleKinds:['core','check-direction']};
for(const p of propositions){assert.ok(p.description?.trim(),`K1 thiếu mô tả: ${p.id}`);assert.ok(Array.isArray(p.devices)&&p.devices.length&&p.devices.every(d=>FRAME.devices.includes(d)),`K1 thiếu loại thiết bị: ${p.id}`);}
for(const c of conclusions)assert.ok(Array.isArray(c.devices)&&c.devices.length&&c.devices.every(d=>FRAME.devices.includes(d)),`K1 kết luận thiếu loại thiết bị: ${c.id}`);
for(const r of initialRules){assert.ok(r.name?.trim()&&r.active===true&&FRAME.ruleKinds.includes(r.kind)&&r.seedKey,`K1 luật sai cấu trúc: ${r.id}`);}
for(const g of groups){
 const own=conclusions.filter(c=>c.group===g.id),rules=initialRules.filter(r=>r.group===g.id),asked=new Set(g.questions),ownIds=new Set(own.map(c=>c.id));
 const checks=own.filter(c=>c.id.startsWith('Q_'));
 assert.equal(checks.length,FRAME.checkDirections,`K2 ${g.id}: cần đúng ${FRAME.checkDirections} hướng kiểm tra`);
 assert.ok(g.questions.length>=FRAME.minQuestions&&g.questions.length<=FRAME.maxQuestions,`K3 ${g.id}: số câu hỏi ${g.questions.length}`);
 const usedHere=new Set(rules.flatMap(r=>r.conditions));
 for(const id of g.questions)assert.ok(usedHere.has(id),`K3 ${g.id}: câu hỏi ${id} không được luật nào của nhóm sử dụng`);
 for(const r of rules)for(const id of r.conditions)assert.ok(asked.has(id)||ownIds.has(id),`K4 ${r.id}: điều kiện ${id} không được hỏi trong nhóm ${g.id}`);
 for(const p of propositions.filter(p=>p.group===g.id))assert.ok(asked.has(p.id),`K4 ${g.id}: nhóm chủ không hỏi ${p.id}`);
 // K5 xét riêng từng loại máy: kết luận được phép chọn trên loại máy đó phải suy ra được từ câu hỏi hiển thị cho loại máy đó.
 for(const device of g.devices||FRAME.devices){
  const fits=id=>(atomById[id]?.devices||FRAME.devices).includes(device);
  const usable=rules.filter(r=>fits(r.conclusion));
  const reach=new Set(g.questions.filter(fits));let grew=true;while(grew){grew=false;for(const r of usable)if(r.conditions.every(id=>reach.has(id))&&!reach.has(r.conclusion)){reach.add(r.conclusion);grew=true;}}
  for(const c of own.filter(c=>fits(c.id)))assert.ok(reach.has(c.id),`K5 ${g.id}/${device}: ${c.id} không đạt tới được từ câu hỏi của nhóm`);
 }
}
for(const a of initialRules)for(const b of initialRules)if(a!==b&&a.conclusion===b.conclusion&&a.conditions.every(id=>b.conditions.includes(id))&&a.conditions.length<b.conditions.length)assert.fail(`K6 ${b.id} thừa vì ${a.id} đã bao hàm`);
// K7 cặp loại trừ: hai dấu hiệu tồn tại, cùng được hỏi trong một nhóm, và không luật nào đòi cả hai cùng đúng.
for(const [x,y,message] of exclusions){
 assert.ok(observations.has(x)&&observations.has(y)&&x!==y&&message?.trim(),`K7 cặp không hợp lệ: ${x}/${y}`);
 assert.ok(groups.some(g=>g.questions.includes(x)&&g.questions.includes(y)),`K7 ${x}/${y} không cùng nhóm câu hỏi`);
 for(const r of initialRules)assert.ok(!(r.conditions.includes(x)&&r.conditions.includes(y)),`K7 ${r.id} đòi cả ${x} và ${y}`);
}
console.log(JSON.stringify({groups:groups.length,observations:propositions.length,conclusions:conclusions.length,propositions:atoms.size,rules:initialRules.length,articles:articles.length,faq:faqs.length,validation:'passed'},null,2));
