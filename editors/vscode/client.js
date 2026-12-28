// Small stdio client for the full-sync subset implemented by src/lsp.py.
const {spawn} = require('node:child_process')

exports.start = function (python, server, binary, root, receive, failed) {
  const child = spawn(python, ['-B',server,'--delta',binary], {windowsHide:true})
  let closed = false, buffer = Buffer.alloc(0), error = ''
  function stop() {
    closed = true
    child.stdin.end()
  }
  function fail(e) {
    if (!closed) {
      stop()
      failed(String(e))
    }
  }
  child.on('error',fail)
  child.stdin.on('error',fail)
  child.stderr.on('data', data => { error = (error + data).slice(-2048) })
  child.on('close', code => fail(error || 'Delta LSP exited: ' + code))
  child.stdout.on('data', data => {
    buffer = Buffer.concat([buffer,data])
    while (!closed) {
      const end = buffer.indexOf('\r\n\r\n')
      if (end < 0) return
      const length = Number(buffer.toString('ascii',0,end).split(':')[1])
      if (!Number.isSafeInteger(length) || length <= 0) return fail('Invalid LSP header')
      if (buffer.length < end+4+length) return
      const body = buffer.subarray(end+4,end+4+length)
      buffer = buffer.subarray(end+4+length)
      let msg
      try { msg = JSON.parse(body.toString()) } catch(e) { return fail(e) }
      if (msg.error || msg.method === 'window/logMessage') return fail((msg.error || msg.params).message)
      if (msg.method === 'delta/proofState') receive(msg.params)
    }
  })
  function send(method, params, id) {
    if (closed) return
    const body = JSON.stringify({jsonrpc:'2.0',method,params,id})
    child.stdin.write('Content-Length: '+Buffer.byteLength(body)+'\r\n\r\n'+body)
  }
  send('initialize',{rootUri:root,capabilities:{},initializationOptions:{proofStates:true}},1)
  return {send, dispose:stop}
}
