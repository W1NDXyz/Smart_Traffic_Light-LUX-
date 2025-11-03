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

// 获取最近2分钟内的新记录
$sql = "SELECT ambulance_count, bomba_count, police_count, timestamp 
        FROM emergency_vehicle_counts 
        WHERE timestamp >= DATE_SUB(NOW(), INTERVAL 2 MINUTE)
        ORDER BY timestamp DESC";
$result = $conn->query($sql);

$new_emergencies = [];
while($row = $result->fetch_assoc()) {
    // 检查是否有新的救护车检测
    if ($row['ambulance_count'] > 0) {
        $new_emergencies[] = [
            "vehicle_type" => "ambulance",
            "direction" => "north",
            "timestamp" => $row['timestamp']
        ];
    }
    // 检查是否有新的警车检测
    if ($row['police_count'] > 0) {
        $new_emergencies[] = [
            "vehicle_type" => "police",
            "direction" => "north", 
            "timestamp" => $row['timestamp']
        ];
    }
    // 检查是否有新的消防车检测
    if ($row['bomba_count'] > 0) {
        $new_emergencies[] = [
            "vehicle_type" => "bomba",
            "direction" => "north",
            "timestamp" => $row['timestamp']
        ];
    }
}

echo json_encode([
    "success" => true,
    "new_emergencies" => $new_emergencies
]);

$conn->close();
?>