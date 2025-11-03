<?php
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

// 数据库连接
$servername = "localhost";
$username = "root";
$password = "";
$dbname = "finaldatabase";

$conn = new mysqli($servername, $username, $password, $dbname);
if ($conn->connect_error) {
    die(json_encode(["status" => "error", "message" => "DB连接失败: " . $conn->connect_error]));
}

// 获取最新紧急车辆计数
$emergency_data = [];
$sql = "SELECT ambulance_count, bomba_count, police_count, total_count, timestamp 
        FROM emergency_vehicle_counts 
        ORDER BY timestamp DESC LIMIT 1";
$result = $conn->query($sql);
if ($result->num_rows > 0) {
    $emergency_data = $result->fetch_assoc();
}

// 获取今日统计
$today_stats = [];
$sql_today = "SELECT 
    SUM(ambulance_count) as today_ambulance,
    SUM(bomba_count) as today_bomba, 
    SUM(police_count) as today_police,
    SUM(total_count) as today_total
    FROM emergency_vehicle_counts 
    WHERE DATE(timestamp) = CURDATE()";
$result_today = $conn->query($sql_today);
if ($result_today->num_rows > 0) {
    $today_stats = $result_today->fetch_assoc();
}

// 获取当前交通灯状态
$traffic_lights = [];
$sql_lights = "SELECT lane, light_color FROM current_traffic_lights";
$result_lights = $conn->query($sql_lights);
while($row = $result_lights->fetch_assoc()) {
    $traffic_lights[$row['lane']] = $row['light_color'];
}

// 组合所有数据
$response = [
    "status" => "success",
    "data" => [
        "emergency_counts" => $emergency_data,
        "today_stats" => $today_stats,
        "traffic_lights" => $traffic_lights,
        "last_updated" => date("Y-m-d H:i:s")
    ]
];

echo json_encode($response);
$conn->close();
?>