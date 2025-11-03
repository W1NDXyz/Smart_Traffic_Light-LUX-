<?php
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

$servername = "localhost";
$username = "root";
$password = "";
$dbname = "finaldatabase";

$conn = new mysqli($servername, $username, $password, $dbname);
if ($conn->connect_error) {
    die(json_encode(["success" => false, "error" => "DB连接失败: " . $conn->connect_error]));
}

// 获取最新的紧急车辆计数
$sql = "SELECT ambulance_count, bomba_count, police_count, total_count, timestamp 
        FROM emergency_vehicle_counts 
        ORDER BY timestamp DESC LIMIT 1";
$result = $conn->query($sql);

if ($result->num_rows > 0) {
    $row = $result->fetch_assoc();
    echo json_encode([
        "success" => true,
        "ambulance" => $row['ambulance_count'],
        "police" => $row['police_count'],
        "fire_truck" => $row['bomba_count'],
        "total" => $row['total_count'],
        "last_detection" => $row['timestamp'],
        "current_date" => date('Y-m-d'),
        "session_start" => date('Y-m-d H:i:s') // 使用当前时间作为session开始
    ]);
} else {
    // 如果没有数据，返回默认值
    echo json_encode([
        "success" => true,
        "ambulance" => 0,
        "police" => 0,
        "fire_truck" => 0,
        "total" => 0,
        "last_detection" => "No detections",
        "current_date" => date('Y-m-d'),
        "session_start" => date('Y-m-d H:i:s')
    ]);
}

$conn->close();
?>