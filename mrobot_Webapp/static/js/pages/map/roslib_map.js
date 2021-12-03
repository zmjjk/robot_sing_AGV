// 外部导入js文件时以下代码不必声明为function init()
// Connect to ROS.
var ros_nav = new ROSLIB.Ros({
  url: 'ws://localhost:9090'
});

//判断是否连接成功并输出相应的提示消息到web控制台
ros_nav.on('connection', function () {
  console.log('Connected to websocket server.');
});

ros_nav.on('error', function (error) {
  console.log('Error connecting to websocket server: ', error);
  ros_nav.on('connection', function () {
    console.log('Reconnected to websocket server.');
  });
});

// Create the main viewer.
var viewer = new ROS2D.Viewer({
  divID: 'nav',
  width: 750, //  画布尺寸
  height: 600
});

// Setup the nav client.
var nav = NAV2D.OccupancyGridClientNav({
  ros: ros_nav,
  rootObject: viewer.scene,
  viewer: viewer,
  serverName: '/move_base' //  serverName 改为 /move_base
});
