<?php
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

$servername = "localhost";
$username = "root";
$password = "";
$dbname = "finaldatabase";

$conn = new mysqli($servername, $username, $password, $dbname);
if ($conn->connect_error) {
    die(json_encode(["success" => false, "error" => "DB连接失败"]));
}

// 获取POST数据
$lane = $_POST['lane'] ?? '';
$color = $_POST['color'] ?? '';

if (!in_array($lane, ['north', 'south', 'east', 'west']) || !in_array($color, ['red', 'yellow', 'green'])) {
    echo json_encode(["success" => false, "error" => "无效的参数"]);
    exit;
}

// 更新数据库
$sql = "UPDATE current_traffic_lights SET light_color = ?, cycle_running = FALSE WHERE lane = ?";
$stmt = $conn->prepare($sql);
$stmt->bind_param("ss", $color, $lane);

if ($stmt->execute()) {
    echo json_encode(["success" => true, "message" => "信号灯已更新"]);
} else {
    echo json_encode(["success" => false, "error" => "更新失败"]);
}

$stmt->close();
$conn->close();
?>