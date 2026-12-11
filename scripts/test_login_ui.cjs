const fs = require('fs');
const vm = require('vm');
const assert = require('assert/strict');
(async () => {
  for (const fail of [true, false]) {
    const nodes = {'login-form': {addEventListener: (_, fn) => {nodes.submit = fn;}},
      'login-submit': {}, 'login-username': {value:'fixture'}, 'login-password': {value:'synthetic-password'}, 'login-alert': {}};
    const document = {getElementById: id => nodes[id], addEventListener: (_, fn) => fn()};
    let shown;
    const HttpLab = {establishBrowserSession: async () => {if(fail) throw new Error('Tên đăng nhập hoặc mật khẩu không chính xác. Vui lòng kiểm tra và thử lại.');}, showAlert: (_,__,message) => {shown=message;}};
    vm.runInNewContext(fs.readFileSync('static/js/login.js','utf8'),{document,HttpLab});
    await nodes.submit({preventDefault(){}});
    assert.equal(nodes['login-username'].value,'fixture');
    assert.equal(nodes['login-password'].value,'');
    assert.equal(nodes['login-submit'].disabled,false);
    if(fail) assert.match(shown,/Tên đăng nhập/);
  }
  console.log('PASS: login success/failure clears password, preserves username and restores button');
})().catch(error=>{console.error(error);process.exitCode=1;});
