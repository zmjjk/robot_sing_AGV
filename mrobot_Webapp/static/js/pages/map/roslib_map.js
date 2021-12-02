  /**
   * Setup all GUI elements when the page is loaded.
   */
   function init() {
    // Connect to ROS.
    var ros_nav = new ROSLIB.Ros({
      url : 'ws://localhost:9090'
    });

    // Create the main viewer.
    var viewer = new ROS2D.Viewer({
      divID : 'nav',
      width : 750, //  画布尺寸
      height : 600
    });

    // Setup the nav client.
    var nav = NAV2D.OccupancyGridClientNav({
      ros : ros_nav,
      rootObject : viewer.scene,
      viewer : viewer,
      serverName : '/move_base' //  serverName 改为 /move_base
    });
  }