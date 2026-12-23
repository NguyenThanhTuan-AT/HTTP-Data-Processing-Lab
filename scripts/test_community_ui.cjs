// State regression only; not browser execution evidence.
const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const elements=new Map();
function element(tag='div'){return {tag,value:'',textContent:'',dataset:{},attrs:{},children:[],listeners:{},addEventListener(type,fn){this.listeners[type]=fn;},append(child){this.children.push(child);},replaceChildren(...children){this.children=children;},setAttribute(name,value){this.attrs[name]=value;}};}
function $(id){if(!elements.has(id))elements.set(id,element());return elements.get(id);}
const viewed=[];
const context=vm.createContext({$,viewed,api:'/api/research/',securityBusy:false,securityAction:action=>action(),document:{createElement:element,querySelectorAll(selector){return selector==='#community-rows tr[data-comment-id]'?$('community-rows').children:[];},addEventListener(){}}});
vm.runInContext(fs.readFileSync('research/static/community.js','utf8'),context);
const run=s=>vm.runInContext(s,context);
const states=(expected,readOnly)=>{
  assert.deepEqual(['post','put','patch','delete'].map(x=>!$('community-'+x).disabled),expected);
  assert.equal($('community-source').readOnly,readOnly);
  assert.equal($('community-sample').disabled,run('!communityProfile.authenticated||securityBusy'));
};
states([false,false,false,false],true);
run("communityIdentity({username:'attacker_demo',display_name:'User 01',role:'member',authenticated:true})");
states([true,false,false,false],false);
$('community-sample').value='format';$('community-sample').listeners.change();
assert.equal($('community-source').value,'<b>Sản phẩm rất tốt!</b>');
run("communitySelected={id:1,author:'attacker_demo',source:'own'};communitySyncControls()");
states([false,true,true,true],false);
run("communitySelected={id:2,author:'victim_demo',source:'other'};communitySyncControls()");
states([false,false,false,false],true);
$('community-sample').value='special';$('community-sample').listeners.change();
assert.equal(run('communitySelected'),null);
assert.equal($('community-source').value,run('communitySamples.special'));
states([true,false,false,false],false);
run("communityIdentity({username:'admin_demo',role:'moderator',authenticated:true});communitySelected={id:2,author:'victim_demo'};communitySyncControls()");
states([false,false,false,true],true);
run('communityClearSelection()');
states([true,false,false,false],false);
run("communityIdentity({username:'Guest',role:'guest',authenticated:false})");
states([false,false,false,false],true);
console.log('PASS: seven community permission control states (mock).');
run("communityView=id=>viewed.push(id);communityDraw({product:{name:'Test'},comments:[{id:9,author:'member',source:'Plain text',created_at:'test'}]})");
const row=$('community-rows').children[0];
assert.equal(row.dataset.commentId,'9');assert.equal(row.tabIndex,0);
assert.deepEqual(row.children.map(cell=>cell.tag),['td','td','td','td']);
row.listeners.click();row.listeners.keydown({key:'Enter',preventDefault(){}});row.listeners.keydown({key:' ',preventDefault(){}});
assert.deepEqual(viewed,[9,9,9]);
run("communityTab='comments';securityTab='community'");
run('securityBusy=true;communityRequestView(9)');assert.deepEqual(viewed,[9,9,9]);
run('securityBusy=false;communityDrainView()');assert.deepEqual(viewed,[9,9,9,9]);
run('communitySelected={id:9,author:"member"};communitySyncControls()');assert.equal(row.attrs['aria-current'],'true');
run('communityClearSelection()');assert.equal(row.attrs['aria-current'],'false');
console.log('PASS: clickable row, keyboard selection, highlight and no separate View button (mock).');

run("communityIdentity({username:'victim_demo',role:'member',authenticated:true});communityDraw({product:{name:'Test'},comments:[{id:2,author:'victim_demo',source:'Đẹp ghê',created_at:'test'}]})");
assert.equal(run("integrityOverlayShow({source_comment_id:2,author:'victim_demo',original_source:'Đẹp ghê',source:'Xấu quá',armed:false})"),true);
assert.equal($('community-rows').children[0].children[2].textContent,'Xấu quá');
assert.ok($('community-rows').children[0].children[2].children[0].textContent.includes('gốc giữ nguyên'));
run('communityClearSelection()');assert.equal($('community-rows').children[0].children[2].textContent,'Đẹp ghê');
console.log('PASS: overlay same row, clear restores original.');

// Verify the original button objects are reused and authorization stays unchanged.
run("communityIdentity({username:'admin_demo',role:'moderator',authenticated:true});communitySelected={id:2,author:'victim_demo'};communitySyncControls()");
const originalButtons=['post','put','patch','delete','unselect'].map(k=>$('community-'+k));
$('community-method-actions').replaceChildren(...originalButtons);
run('communityUiImpactSet(true)');
assert.deepEqual($('community-method-actions').children,[originalButtons[3],originalButtons[0],originalButtons[1],originalButtons[2],originalButtons[4]]);
assert.equal($('community-put').hidden,true);assert.equal($('community-patch').hidden,true);
assert.equal(run('communityUiImpactSnapshot().methods'),'DELETE, POST');
assert.ok(originalButtons.slice(0,4).every(b=>b.disabled));assert.equal(originalButtons[4].disabled,false);
run('communitySyncControls()');assert.ok(originalButtons.slice(0,4).every(b=>b.disabled));
run('communityClearSelection()');
assert.deepEqual($('community-method-actions').children,originalButtons);
assert.equal($('community-put').hidden,false);assert.equal($('community-patch').hidden,false);
assert.equal($('community-method-actions').dataset.impact,'false');
assert.equal($('community-post').disabled,false);
console.log('PASS: actual controls reordered, hidden, mutation disabled, then restored (mock).');

run("communitySelected={id:2,author:'victim_demo',sample_kind:'fixture'};communityUiImpactSet(true)");
$('community-sample').value='text';$('community-sample').listeners.change();
assert.equal(run('communitySelected'),null);
assert.equal(run('communityUiImpact'),false);
assert.equal($('community-put').hidden,false);
assert.equal($('community-post').disabled,false);
assert.equal($('community-sample').value,'text');
console.log('PASS: changing sample exits selection and restores controls without manual unselect.');

(async()=>{
  const profile={username:'victim_demo',role:'member',authenticated:true,display_name:'User 02'};
  const guest={username:'Guest',role:'guest',authenticated:false};
  const requests=[];
  context.profile=profile;context.communitySend=async(method,path)=>{requests.push([method,path]);return {status:200,data:guest}};
  run('communityIdentity(profile)');
  const sample={id:15,sample_kind:'session',author:'attacker_demo'};
  context.sample=sample;
  assert.equal((await run("communityDemoLogout({...sample,author:'victim_demo'},profile)")).applied,false);
  assert.equal((await run("communityDemoLogout({...sample,sample_kind:'cookie'},profile)")).applied,false);
  assert.equal(requests.length,0);
  assert.equal((await run('communityDemoLogout(sample,profile)')).confirmed,true);
  assert.deepEqual(requests,[['POST','logout/'],['GET','session/']]);
  assert.equal(run('communityProfile.authenticated'),false);
  assert.equal(run('communityTab'),'session');
  assert.equal($('community-session-impact-alert').hidden,false);
  states([false,false,false,false],true);
  run('communityIdentity(profile)');
  assert.equal($('community-session-impact-alert').hidden,true);
  console.log('PASS: verified demo logout, self-view and wrong-sample exclusions, guest state and re-login.');
  context.safeResearchURL=value=>value;
  let pendingResolve;context.fetch=()=>new Promise(resolve=>{pendingResolve=resolve;});
  run("communityTab='comments';securityTab='community'");
  const background=run('communityRefreshOnReturn()');
  assert.equal(run('securityBusy'),false);
  // A foreground interaction wins over a stale background identity response.
  run('communityRequestEpoch++');
  pendingResolve({ok:true,json:async()=>guest});
  await background;
  assert.equal(run('communityProfile.authenticated'),true);
  console.log('PASS: passive focus refresh never locks controls or applies stale identity.');
})().catch(err=>{console.error(err);process.exitCode=1;});

run("communityDraw({product:{name:'Test'},samples:{fixture:{title:'Mẫu thao túng giao diện',source:'fixed script'}},comments:[{id:10,author:'attacker_demo',sample_kind:'fixture',source:'fixed script',created_at:'2026-12-22T16:00:00Z'}]})");
assert.equal($('community-rows').children[0].children[2].textContent,'Mẫu thao túng giao diện');
assert.ok(!$('community-rows').children[0].children[2].textContent.includes('fixed script'));
assert.ok(!$('community-rows').children[0].children[3].textContent.includes('T16:'));
console.log('PASS: compact sample list and human-readable time.');
