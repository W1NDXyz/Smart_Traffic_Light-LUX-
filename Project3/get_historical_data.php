<?php
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

$servername = "localhost";
$username = "root";
$password = "";
$dbname = "finaldatabase";

$conn = new mysqli($servername, $username, $password, $dbname);
if ($conn->connect_error) {
    die(json_encode(["status" => "error", "message" => "DB连接失败"]));
}

// 获取最近24小时数据（用于图表）
$sql = "SELECT 
    DATE_FORMAT(timestamp, '%H:00') as hour,
    SUM(ambulance_count) as ambulance,
    SUM(bomba_count) as bomba,
    SUM(police_count) as police
    FROM emergency_vehicle_counts 
    WHERE timestamp >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
    GROUP BY HOUR(timestamp)
    ORDER BY timestamp";

$result = $conn->query($sql);
$chart_data = [];
while($row = $result->fetch_assoc()) {
    $chart_data[] = $row;
}

echo json_encode([
    "status" => "success",
    "data" => $chart_data
]);

$conn->close();
?>