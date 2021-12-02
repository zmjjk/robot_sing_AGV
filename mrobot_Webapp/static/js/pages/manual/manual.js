$('#joyPanel').click(function(e) {
  e.stopPropagation();
  $('#joyPanel').resize();
});

function select(val) {
  return document.querySelector(val);
}

new Joystick({
  zone: select('.joystickBox')
})
.init()
.onStart = function(distanceX, distanceY) {
  window.parent.CmdRunPublish(distanceX, distanceY);
}
