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

$date = $_GET['date'] ?? date('Y-m-d');

// 获取当日总统计
$sql = "SELECT 
        SUM(ambulance_count) as total_ambulance,
        SUM(police_count) as total_police, 
        SUM(bomba_count) as total_fire,
        SUM(total_count) as total
        FROM emergency_vehicle_counts 
        WHERE DATE(timestamp) = ?";
$stmt = $conn->prepare($sql);
$stmt->bind_param("s", $date);
$stmt->execute();
$result = $stmt->get_result();
$row = $result->fetch_assoc();

$summary = [
    "total" => $row['total'] ?? 0,
    "ambulance" => $row['total_ambulance'] ?? 0,
    "police" => $row['total_police'] ?? 0,
    "fireTruck" => $row['total_fire'] ?? 0,
    "dayShift" => $row['total'] ?? 0, // 简化：使用总数
    "nightShift" => 0,
    "nightAmbulance" => 0,
    "nightPolice" => 0,
    "nightFireTruck" => 0
];

echo json_encode([
    "success" => true,
    "summary" => $summary
]);

$stmt->close();
$conn->close();
?>