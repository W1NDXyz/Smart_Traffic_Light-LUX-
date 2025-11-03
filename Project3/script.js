///// Elements /////
const alertSound = document.getElementById("alertSound");
const manualToggle = document.getElementById("manualToggle");
const emergencyAlert = document.getElementById("emergencyAlert");
const logTableBody = document.querySelector("#logTable tbody");
const autoStatus = document.getElementById("autoStatus");
const lastDetectionEl = document.getElementById("lastDetection");
const emergencyCountEl = document.getElementById("emergencyCount");
const tempEl = document.getElementById("temp");
const humidityEl = document.getElementById("humidity");
const conditionEl = document.getElementById("condition");
const sessionInfoEl = document.getElementById("sessionInfo");
const currentDateEl = document.getElementById("currentDate");
const datePicker = document.getElementById("datePicker"); 
const dailyReportModal = document.getElementById("dailyReportModal");
const dailyReportClose = document.getElementById("dailyReportClose");
const dailyReportContent = document.getElementById("dailyReportContent");

///// State /////
let totalAmb = 0, totalPol = 0, totalFire = 0;
let sessionStart = new Date();
let emergencyOverride = false;
let cycleRunning = false;
let currentLaneIndex = 0;
const lanes = ["north", "south", "east", "west"];
let cycleTimer = null;

///// Debug Function /////
function updateDebugStatus(message) {
  const debugEl = document.getElementById('debugStatus');
  if (debugEl) {
    debugEl.textContent = message + ' - ' + new Date().toLocaleTimeString();
  }
}

///// Utility /////
function nowTime(){return new Date().toLocaleTimeString();}
function prettyDate(date=new Date()){return date.toISOString().split("T")[0];}
function updateSessionInfo(){ sessionInfoEl.textContent = `Detected since ${sessionStart.toLocaleString()}`;}
function updateDateCard(){ 
  const today = prettyDate();
  currentDateEl.textContent = today;
  if(datePicker) datePicker.value = today;
}

///// Charts /////
const lineCtx = document.getElementById("vehicleLineChart").getContext("2d");
const pieCtx = document.getElementById("vehiclePieChart").getContext("2d");
const labels = [], ambSeries = [], polSeries = [], fireSeries = [];

const vehicleLineChart = new Chart(lineCtx,{
  type:"line",
  data:{labels,datasets:[
    {label:"Ambulance",data:ambSeries,borderColor:"#00ffa6",borderWidth:3,tension:0.4,pointRadius:0},
    {label:"Police",data:polSeries,borderColor:"#1eb5ff",borderWidth:3,tension:0.4,pointRadius:0},
    {label:"Fire Truck",data:fireSeries,borderColor:"#ff5e5e",borderWidth:3,tension:0.4,pointRadius:0}
  ]},
  options:{maintainAspectRatio:false,plugins:{legend:{labels:{color:"#eaffea"}}}}
});

const vehiclePieChart = new Chart(pieCtx,{
  type:"doughnut",
  data:{labels:["Ambulance","Police","Fire Truck"],datasets:[{data:[0,0,0],borderWidth:2,borderColor:"#0a0a0a",backgroundColor:["#00ffa6","#1eb5ff","#ff5e5e"]}]},
  options:{maintainAspectRatio:false,cutout:"68%",plugins:{legend:{display:false}}}
});

function updatePieLegend(){
  const total = totalAmb+totalPol+totalFire;
  const pct = v => total?((v/total)*100).toFixed(1)+"%":"0%";
  document.getElementById("pieLegend").innerHTML=`
    <div>🚑 Ambulance: ${totalAmb} (${pct(totalAmb)})</div>
    <div>🚓 Police: ${totalPol} (${pct(totalPol)})</div>
    <div>🚒 Fire Truck: ${totalFire} (${pct(totalFire)})</div>
  `;
}

function updateCharts(){
  const t=nowTime();
  labels.push(t); if(labels.length>10) labels.shift();
  ambSeries.push(totalAmb); if(ambSeries.length>10) ambSeries.shift();
  polSeries.push(totalPol); if(polSeries.length>10) polSeries.shift();
  fireSeries.push(totalFire); if(fireSeries.length>10) fireSeries.shift();
  vehicleLineChart.update();
  vehiclePieChart.data.datasets[0].data=[totalAmb,totalPol,totalFire];
  vehiclePieChart.update();
  updatePieLegend();
}

///// Popup /////
function showPopup(message,type="info",duration=3000){
  const popup=document.getElementById("popupMessage");
  const text=document.getElementById("popupText");
  if(!popup||!text) return;
  popup.className="popup show";
  popup.style.background = type==="emergency"?"rgba(255,51,51,0.9)": type==="weather"?"rgba(255,200,0,0.9)": type==="success"?"rgba(0,200,100,0.9)":"rgba(40,40,40,0.9)";
  text.textContent=message;
  setTimeout(()=>{popup.classList.add("fade-out"); setTimeout(()=>popup.classList.add("hidden"),600)},duration);
}

function showEmergencyPopup(message,duration=4000){
  emergencyAlert.textContent=message;
  emergencyAlert.style.background="rgba(255,51,51,0.9)";
  emergencyAlert.classList.remove("hidden");
  clearTimeout(emergencyAlert.hideTimeout);
  emergencyAlert.hideTimeout=setTimeout(()=>{emergencyAlert.classList.add("hidden")},duration);
}

///// Database Functions - Get REAL Data from MySQL /////
async function fetchVehicleCounts() {
  try {
    const response = await fetch('get_vehicle_counts.php');
    const data = await response.json();
    
    console.log('API Response:', data); // 添加调试
    
    if(data.success) {
      // 修复：变量名匹配
      totalAmb = data.ambulance || 0;
      totalPol = data.police || 0;
      totalFire = data.fire_truck || 0;
      
      // 更新dashboard元素
      emergencyCountEl.textContent = totalAmb + totalPol + totalFire;
      
      // 更新最后检测时间
      if(data.last_detection && data.last_detection !== "No detections") {
        lastDetectionEl.textContent = new Date(data.last_detection).toLocaleTimeString();
      } else {
        lastDetectionEl.textContent = "-";
      }
      
      // 更新session信息（如果API返回）
      if(data.session_start) {
        sessionStart = new Date(data.session_start);
        updateSessionInfo();
      }
      
      // 更新日期（如果API返回）
      if(data.current_date) {
        currentDateEl.textContent = data.current_date;
        if(datePicker) datePicker.value = data.current_date;
      }
      
      updateCharts();
      
      console.log('Updated counts:', { totalAmb, totalPol, totalFire });
    }
  } catch (error) {
    console.error('Error fetching vehicle counts:', error);
    updateDebugStatus('Error: ' + error.message);
  }
}

async function fetchLogsByDate(date) {
  try {
    const response = await fetch(`get_logs_by_date.php?date=${date}`);
    const data = await response.json();
    
    if(data.success) {
      logTableBody.innerHTML = "";
      data.logs.forEach(log => {
        const tr = document.createElement("tr");
        tr.innerHTML = `<td>${log.time}</td><td>${log.vehicle_type}</td><td>${log.direction}</td>`;
        logTableBody.appendChild(tr);
      });
    }
  } catch (error) {
    console.error('Error fetching logs:', error);
  }
}

///// Check for New Emergencies from Database /////
async function checkForNewEmergencies() {
  try {
    const response = await fetch('get_recent_emergencies.php');
    const data = await response.json();
    
    console.log('New emergencies check:', data); // 调试
    
    if(data.success && data.new_emergencies && data.new_emergencies.length > 0) {
      data.new_emergencies.forEach(emergency => {
        // 处理新的紧急事件
        handleRealEmergency(emergency);
      });
    }
  } catch (error) {
    console.error('Error checking new emergencies:', error);
  }
}

///// Handle REAL Emergency from Database /////
function handleRealEmergency(emergency) {
  const type = emergency.vehicle_type;
  const lane = emergency.direction;

  // Play alert sound
  try { 
    if(alertSound) {
      alertSound.currentTime = 0; 
      alertSound.play(); 
    }
  } catch (e) {}

  // Show emergency popup
  showEmergencyPopup(`🚨 ${type.toUpperCase()} detected in ${lane.toUpperCase()} lane!`);

  // Update counts based on vehicle type
  if(type === "ambulance") totalAmb++;
  else if(type === "police") totalPol++;
  else if(type === "bomba" || type === "fire_truck") totalFire++;

  // Update dashboard
  emergencyCountEl.textContent = totalAmb + totalPol + totalFire;
  lastDetectionEl.textContent = nowTime();
  updateCharts();

  // Refresh logs to show new emergency
  fetchLogsByDate(prettyDate());

  // Emergency traffic light control
  emergencyOverride = true;
  stopTrafficCycle();
  setLight(lane.toLowerCase(), "green");
  
  setTimeout(() => {
    emergencyOverride = false;
    setLight(lane.toLowerCase(), "red");
    if (!manualToggle.checked) nextLaneCycle();
  }, 6000);
}

///// Traffic Lights Functions /////
async function updateTrafficLights() {
  try {
    const response = await fetch('get_traffic_lights.php');
    const data = await response.json();
    
    if(data.success) {
      // Set lights based on database data
      data.lights.forEach(light => {
        setLight(light.lane, light.color);
      });
      
      // Update cycle running status
      cycleRunning = data.cycle_running || false;
    }
  } catch (error) {
    console.error('Error fetching traffic lights:', error);
  }
}

function setLight(lane,color){
  document.querySelectorAll(".traffic-column").forEach(col=>{
    const laneName=col.dataset.lane.toLowerCase();
    col.querySelectorAll(".btn").forEach(b=>b.classList.remove("active"));
    if(laneName===lane) col.querySelector(`.btn.${color}`)?.classList.add("active");
    else col.querySelector(".btn.red")?.classList.add("active");
  });
}

function startTrafficCycle(){ 
  if(cycleRunning || manualToggle.checked) return; 
  cycleRunning=true; 
  nextLaneCycle();
}

function nextLaneCycle(){
  if(!cycleRunning || manualToggle.checked || emergencyOverride) return;
  const lane=lanes[currentLaneIndex];
  const next=()=>{currentLaneIndex=(currentLaneIndex+1)%lanes.length; nextLaneCycle();};
  setLight(lane,"red");
  cycleTimer=setTimeout(()=>{
    setLight(lane,"yellow");
    cycleTimer=setTimeout(()=>{
      setLight(lane,"green");
      cycleTimer=setTimeout(()=>{
        setLight(lane,"yellow");
        cycleTimer=setTimeout(()=>{setLight(lane,"red"); next();},2000);
      },5000);
    },2000);
  },1000);
}

function stopTrafficCycle(){
  cycleRunning=false; 
  clearTimeout(cycleTimer);
}

function manualControl(lane,color){
  if(!manualToggle.checked){ 
    showPopup("⚠️ Switch to Manual Mode first!","weather",2500); 
    return; 
  }
  stopTrafficCycle();
  
  // Send manual control to database
  fetch('update_traffic_light.php', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: `lane=${lane.toLowerCase()}&color=${color}`
  })
  .then(response => response.json())
  .then(data => {
    if(data.success) {
      setLight(lane.toLowerCase(),color);
      showPopup(`🔴 Manual Control: ${lane} → ${color.toUpperCase()}`,"success",2500);
    }
  })
  .catch(error => {
    console.error('Error setting traffic light:', error);
  });
}
window.manualControl=manualControl;

///// Weather API /////
async function fetchWeather() {
  try {
    // 简化天气显示
    tempEl.textContent = "28°C";
    humidityEl.textContent = "85%";
    conditionEl.textContent = "Sunny";
  } catch (error) {
    console.error('Error fetching weather:', error);
    tempEl.textContent = "28°C";
    humidityEl.textContent = "85%";
    conditionEl.textContent = "Sunny";
  }
}

///// Daily Report /////
async function showDateModal(date) {
  try {
    const response = await fetch(`get_daily_report.php?date=${date}`);
    const data = await response.json();
    
    if(data.success) {
      const summary = data.summary;
      let html = `
        <div class="date-info">
          <h3>📊 Daily Report - ${date}</h3>
          <strong>Total Emergency Vehicles:</strong> ${summary.total}<br>
          🚑 Ambulance: ${summary.ambulance}<br>
          🚓 Police: ${summary.police}<br>
          🚒 Fire Truck: ${summary.fireTruck}<br>
        </div>
      `;
      dailyReportContent.innerHTML = html;
      dailyReportModal.classList.remove("hidden");
    }
  } catch (error) {
    console.error('Error fetching daily report:', error);
    dailyReportContent.innerHTML = `<p>Error loading report for ${date}</p>`;
    dailyReportModal.classList.remove("hidden");
  }
}

// Close modal
if(dailyReportClose) {
  dailyReportClose.addEventListener("click", () => {
    dailyReportModal.classList.add("hidden");
  });
}

// Open modal from date card
if(document.getElementById("dateCard")) {
  document.getElementById("dateCard").addEventListener("click", () => {
    showDateModal(prettyDate());
  });
}

// Update modal when date picker changes
if(datePicker){
  datePicker.addEventListener("change", () => {
    showDateModal(datePicker.value);
    fetchLogsByDate(datePicker.value);
  });
}

///// Manual Toggle /////
if(manualToggle) {
  manualToggle.addEventListener("change", e=>{
    if(e.target.checked){
      autoStatus.textContent="OFFLINE";
      autoStatus.classList.add("offline");
      autoStatus.classList.remove("online");
      stopTrafficCycle();
      showPopup("⚠️ Manual Mode Enabled — Traffic Lights can now be controlled","weather",3000);
    } else {
      autoStatus.textContent="ONLINE";
      autoStatus.classList.remove("offline");
      autoStatus.classList.add("online");
      showPopup("✅ Auto Mode Resumed — Traffic Lights running automatically","success",3000);
      if(!emergencyOverride) startTrafficCycle();
    }
  });
}

///// Initialization /////
document.addEventListener('DOMContentLoaded', function() {
  console.log('Dashboard initialized - loading real data from database');
  updateDebugStatus('Starting initialization');
  
  updateDateCard();
  updateSessionInfo();
  
  // 加载真实数据
  fetchVehicleCounts().then(() => {
    updateDebugStatus('Data loaded successfully');
  }).catch(error => {
    updateDebugStatus('Error loading data: ' + error.message);
  });
  
  fetchWeather();
  fetchLogsByDate(prettyDate());
  updateTrafficLights();
  
  startTrafficCycle();

  // Poll for new emergencies every 3 seconds
  setInterval(checkForNewEmergencies, 3000);
  
  // Update traffic lights every 2 seconds
  setInterval(updateTrafficLights, 2000);
  
  // Refresh data every 20 seconds
  setInterval(fetchVehicleCounts, 20000);
});

// Close modal when clicking outside
window.addEventListener('click', function(event) {
  if(event.target === dailyReportModal) {
    dailyReportModal.classList.add("hidden");
  }
});