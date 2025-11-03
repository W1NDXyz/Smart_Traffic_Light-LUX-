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

// 从 emergency_vehicle_counts 生成日志记录
$sql = "SELECT timestamp, ambulance_count, bomba_count, police_count 
        FROM emergency_vehicle_counts 
        WHERE DATE(timestamp) = ? 
        ORDER BY timestamp DESC";
$stmt = $conn->prepare($sql);
$stmt->bind_param("s", $date);
$stmt->execute();
$result = $stmt->get_result();

$logs = [];
while($row = $result->fetch_assoc()) {
    $time = date('H:i:s', strtotime($row['timestamp']));
    
    // 为每个检测到的车辆创建日志条目
    if ($row['ambulance_count'] > 0) {
        $logs[] = [
            "vehicle_type" => "Ambulance",
            "direction" => "North", // 默认方向
            "time" => $time
        ];
    }
    if ($row['police_count'] > 0) {
        $logs[] = [
            "vehicle_type" => "Police", 
            "direction" => "North",
            "time" => $time
        ];
    }
    if ($row['bomba_count'] > 0) {
        $logs[] = [
            "vehicle_type" => "Fire Truck",
            "direction" => "North",
            "time" => $time
        ];
    }
}

// 如果没有日志，添加一个示例
if (empty($logs)) {
    $logs[] = [
        "vehicle_type" => "No emergencies",
        "direction" => "-",
        "time" => "00:00:00"
    ];
}

echo json_encode([
    "success" => true,
    "logs" => $logs
]);

$stmt->close();
$conn->close();
?>