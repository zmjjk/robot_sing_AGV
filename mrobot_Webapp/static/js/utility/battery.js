var b = document.querySelector("#animated .battery");
var p = document.querySelector(".precent");

(function updateBattery() {
    //b.dataset.charge = Math.floor(Math.random() * 11);
    b.dataset.charge = parseInt(window.parent.cmdState.currentPower/10);
    p.textContent = window.parent.cmdState.currentPower + "%";
    setTimeout(updateBattery, 1000);
})();