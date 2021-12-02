function Joystick(opt) {
  if (!opt.zone) return;
  var disabledColor = opt && opt.disabledColor || true;

  this.options = {
    mode: opt && opt.mode || 'static',
    size: opt && opt.size || 200,
    color: disabledColor ? 'ddd' : (opt && opt.color || '#eee'),
    position: opt && opt.position || {
      left: '50%',
      top: '50%'
    },
    zone: opt && opt.zone
  };

  this.distance = 0;
  this.distanceX = 0;
  this.distanceY = 0;
  this.angle = null;
  this.time = null;
}

Joystick.prototype.init = function() {
  var manager = nipplejs.create(this.options);
  this.manager = manager;
  this._on();
  return this;
}

Joystick.prototype._on = function() {
  var me = this;
  this.manager
    .on('start', function (evt, data) {
      me.time = setInterval(() => {
        me.onmove && me.onmove(me.distanceX,me.distanceY);
        me.onStart && me.onStart(me.distanceX,me.distanceY);
      }, 100);
    })
    .on('move', function (evt, data) {
      if (data.direction) {
          me.distanceX = data.distanceX;
          me.distanceY = data.distanceY;
      }
    })
    .on('end', function (evt, data) {
      clearInterval(me.time);
      me.onEnd && me.onEnd();
      me.distanceX = 0;
      me.distanceY = 0;
      window.parent.CmdRunPublish(me.distanceX, me.distanceY);
    });
}
