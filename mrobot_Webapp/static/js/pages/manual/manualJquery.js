var timeID;

$(document).ready(function(){
  console.log("intit jqury function");
  timeID = setInterval(InitManualState,1000);
});

function InitManualState(){
  //console.log("InitManualState");

  // controlMode
  if (window.parent.cmdState.controlMode == 0)
  {
    $("#manual").addClass("focus active");
    $("#auto").removeClass("focus active");
  }
  else
  {
    $("#auto").addClass("focus active");
    $("#manual").removeClass("focus active");
  }

  // speedMode
  if (window.parent.cmdState.speedMode == 0)
  {
    $("#low").addClass("focus active");
    $("#normal").removeClass("focus active");
    $("#high").removeClass("focus active");
  }
  else if (window.parent.cmdState.speedMode == 1)
  {
    $("#normal").addClass("focus active");
    $("#low").removeClass("focus active");
    $("#high").removeClass("focus active");
  }
  else
  {
    $("#high").addClass("focus active");
    $("#normal").removeClass("focus active");
    $("#low").removeClass("focus active");
  }

  // motor1 
  if (window.parent.cmdState.motor1Cmd == 0)
  {
    $("#stop1").addClass("focus active");
    $("#rev1").removeClass("focus active");
    $("#fwd1").removeClass("focus active");
  }
  else if (window.parent.cmdState.motor1Cmd == 1)
  {
    $("#fwd1").addClass("focus active");
    $("#rev1").removeClass("focus active");
    $("#stop1").removeClass("focus active");
  }
  else
  {
    $("#rev1").addClass("focus active");
    $("#fwd1").removeClass("focus active");
    $("#stop1").removeClass("focus active");
  }

  // motor2
  if (window.parent.cmdState.motor2Cmd == 0)
  {
    $("#stop2").addClass("focus active");
    $("#rev2").removeClass("focus active");
    $("#fwd2").removeClass("focus active");
  }
  else if (window.parent.cmdState.motor2Cmd == 1)
  {
    $("#fwd2").addClass("focus active");
    $("#rev2").removeClass("focus active");
    $("#stop2").removeClass("focus active");
  }
  else
  {
    $("#rev2").addClass("focus active");
    $("#fwd2").removeClass("focus active");
    $("#stop2").removeClass("focus active");
  }

  // motor3
  if (window.parent.cmdState.motor3Cmd == 0)
  {
    $("#stop3").addClass("focus active");
    $("#rev3").removeClass("focus active");
    $("#fwd3").removeClass("focus active");
  }
  else if (window.parent.cmdState.motor3Cmd == 1)
  {
    $("#fwd3").addClass("active");
    $("#rev3").removeClass("focus active");
    $("#stop3").removeClass("focus active");
  }
  else
  {
    $("#rev3").addClass("active");
    $("#fwd3").removeClass("focus active");
    $("#stop3").removeClass("focus active");
  }

  if(window.parent.initFlag)
  {
    clearInterval(timeID);
  }
}

(function updateSpeed() {
  console.log("updateSpeed");

  $("#leftVel").text(window.parent.cmdState.leftVel);
  $("#rightVel").text(window.parent.cmdState.rightVel);

  setTimeout(updateSpeed, 1000);
})();

//----------control mode----------
$(document).ready(function(){
  $("#manual").click(function(){
    window.parent.cmdControl.cmdCode = 2;
    window.parent.cmdControl.controlMode = 0;
    window.parent.CmdControlPublish();

    $("#manual").addClass("focus active");
    $("#auto").removeClass("focus active");
  });
});

$(document).ready(function(){
  $("#auto").click(function(){
    window.parent.cmdControl.cmdCode = 2;
    window.parent.cmdControl.controlMode = 1;
    window.parent.CmdControlPublish();

    $("#auto").addClass("focus active");
    $("#manual").removeClass("focus active");
  });
});

//----------speed mode----------
$(document).ready(function(){
  $("#low").click(function(){
    window.parent.cmdControl.cmdCode = 3;
    window.parent.cmdControl.speedMode = 0;
    window.parent.CmdControlPublish();

    $("#low").addClass("focus active");
    $("#normal").removeClass("focus active");
    $("#high").removeClass("focus active");
  });
});

$(document).ready(function(){
  $("#normal").click(function(){
    window.parent.cmdControl.cmdCode = 3;
    window.parent.cmdControl.speedMode = 1;
    window.parent.CmdControlPublish();

    $("#normal").addClass("focus active");
    $("#low").removeClass("focus active");
    $("#high").removeClass("focus active");
  });
});

$(document).ready(function(){
  $("#high").click(function(){
    window.parent.cmdControl.cmdCode = 3;
    window.parent.cmdControl.speedMode = 2;
    window.parent.CmdControlPublish();

    $("#high").addClass("focus active");
    $("#normal").removeClass("focus active");
    $("#low").removeClass("focus active");
  });
});

//----------control mode----------
$(document).ready(function(){
  $("#run").click(function(){
    window.parent.cmdControl.cmdCode = 3;
    window.parent.cmdControl.runState = 1;
    window.parent.CmdControlPublish();
  });
});

$(document).ready(function(){
  $("#stop").click(function(){
    window.parent.cmdControl.cmdCode = 3;
    window.parent.cmdControl.runState = 0;
    window.parent.CmdControlPublish();
  });
});

//----------set power----------
$(document).ready(function(){
  $("#set").click(function(){
    alert("Set success!");
    window.parent.cmdControl.cmdCode = 5;
    var power = $("#power").val();
    console.log('power: %s', power);
    window.parent.cmdControl.minPower = parseInt(power);
    console.log('minPower: %d', window.parent.cmdControl.minPower);
    window.parent.CmdControlPublish();
  });
});

//----------motor1 cmd----------
$(document).ready(function(){
  $("#fwd1").click(function(){
    window.parent.cmdControl.cmdCode = 4;
    window.parent.cmdControl.motor1Cmd = 1;
    window.parent.CmdControlPublish();

    $("#fwd1").addClass("focus active");
    $("#rev1").removeClass("focus active");
    $("#stop1").removeClass("focus active");
  });
});

$(document).ready(function(){
  $("#rev1").click(function(){
    window.parent.cmdControl.cmdCode = 4;
    window.parent.cmdControl.motor1Cmd = 2;
    window.parent.CmdControlPublish();

    $("#rev1").addClass("focus active");
    $("#fwd1").removeClass("focus active");
    $("#stop1").removeClass("focus active");
  });
});

$(document).ready(function(){
  $("#stop1").click(function(){
    window.parent.cmdControl.cmdCode = 4;
    window.parent.cmdControl.motor1Cmd = 0;
    window.parent.CmdControlPublish();

    $("#stop1").addClass("focus active");
    $("#rev1").removeClass("focus active");
    $("#fwd1").removeClass("focus active");
  });
});

//----------motor2 cmd----------
$(document).ready(function(){
  $("#fwd2").click(function(){
    window.parent.cmdControl.cmdCode = 5;
    window.parent.cmdControl.motor2Cmd = 1;
    window.parent.CmdControlPublish();
    
    $("#fwd2").addClass("focus active");
    $("#rev2").removeClass("focus active");
    $("#stop2").removeClass("focus active");
  });
});

$(document).ready(function(){
  $("#rev2").click(function(){
    window.parent.cmdControl.cmdCode = 5;
    window.parent.cmdControl.motor2Cmd = 2;
    window.parent.CmdControlPublish();

    $("#rev2").addClass("focus active");
    $("#fwd2").removeClass("focus active");
    $("#stop2").removeClass("focus active");
  });
});

$(document).ready(function(){
  $("#stop2").click(function(){
    window.parent.cmdControl.cmdCode = 5;
    window.parent.cmdControl.motor2Cmd = 0;
    window.parent.CmdControlPublish();

    $("#stop2").addClass("focus active");
    $("#rev2").removeClass("focus active");
    $("#fwd2").removeClass("focus active");
  });
});

//----------motor3 cmd----------
$(document).ready(function(){
  $("#fwd3").click(function(){
    window.parent.cmdControl.cmdCode = 6;
    window.parent.cmdControl.motor3Cmd = 1;
    window.parent.CmdControlPublish();

    $("#fwd3").addClass("focus active");
    $("#rev3").removeClass("focus active");
    $("#stop3").removeClass("focus active");
  });
});

$(document).ready(function(){
  $("#rev3").click(function(){
    window.parent.cmdControl.cmdCode = 6;
    window.parent.cmdControl.motor3Cmd = 2;
    window.parent.CmdControlPublish();

    $("#rev3").addClass("focus active");
    $("#fwd3").removeClass("focus active");
    $("#stop3").removeClass("focus active");
  });
});

$(document).ready(function(){
  $("#stop3").click(function(){
    window.parent.cmdControl.cmdCode = 6;
    window.parent.cmdControl.motor3Cmd = 0;
    window.parent.CmdControlPublish();

    $("#stop3").addClass("focus active");
    $("#rev3").removeClass("focus active");
    $("#fwd3").removeClass("focus active");
  });
});

//----------motor4 cmd----------
$(document).ready(function(){
  $("#fwd4").click(function(){
    window.parent.cmdControl.cmdCode = 7;
    window.parent.cmdControl.motor4Cmd = 1;
    window.parent.CmdControlPublish();
  });
});

$(document).ready(function(){
  $("#rev4").click(function(){
    window.parent.cmdControl.cmdCode = 7;
    window.parent.cmdControl.motor4Cmd = 2;
    window.parent.CmdControlPublish();
  });
});

$(document).ready(function(){
  $("#stop4").click(function(){
    window.parent.cmdControl.cmdCode = 7;
    window.parent.cmdControl.motor4Cmd = 0;
    window.parent.CmdControlPublish();
  });
});