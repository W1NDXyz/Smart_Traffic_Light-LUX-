<?php
// ======== Database Connection ========
$servername = "localhost";
$username = "root"; 
$password = "";
$dbname = "finaldatabase";

$conn = new mysqli($servername, $username, $password, $dbname);
if ($conn->connect_error) {
    die(json_encode(["status" => "error", "message" => "DB Connection failed: " . $conn->connect_error]));
}

// ======== Read JSON Input ========
$input = file_get_contents("php://input");
$data = json_decode($input, true);

if (!$data) {
    echo json_encode(["status" => "error", "message" => "Invalid JSON data"]);
    exit;
}

// ======== 检查是否有完整的计数数据 ========
if (isset($data["ambulance"]) && isset($data["bomba"]) && isset($data["police"])) {
    // 插入完整计数记录
    $ambulance = intval($data["ambulance"]);
    $bomba = intval($data["bomba"]);
    $police = intval($data["police"]);
    $total = $ambulance + $bomba + $police;
    $timestamp = isset($data["time"]) ? $conn->real_escape_string($data["time"]) : date("Y-m-d H:i:s");
    
    $sql = "INSERT INTO emergency_vehicle_counts (ambulance_count, bomba_count, police_count, total_count, timestamp) 
            VALUES ($ambulance, $bomba, $police, $total, '$timestamp')";
            
    if ($conn->query($sql) === TRUE) {
        echo json_encode(["status" => "success", "message" => "All counts inserted successfully"]);
    } else {
        echo json_encode(["status" => "error", "message" => "Insert failed: " . $conn->error]);
    }
} 
// ======== 兼容旧的单个车辆类型数据 ========
elseif (isset($data["vehicle_type"])) {
    $vehicle_type = strtolower(trim($data["vehicle_type"]));
    $valid_types = ["ambulance", "bomba", "police"];
    
    if (!in_array($vehicle_type, $valid_types)) {
        echo json_encode(["status" => "error", "message" => "Invalid vehicle type"]);
        exit;
    }
    
    // 更新最新记录
    $update_sql = "
        UPDATE emergency_vehicle_counts
        SET {$vehicle_type}_count = {$vehicle_type}_count + 1,
            total_count = ambulance_count + bomba_count + police_count
        ORDER BY id DESC
        LIMIT 1
    ";
    
    if ($conn->query($update_sql) === TRUE) {
        echo json_encode(["status" => "success", "message" => "Count updated for $vehicle_type"]);
    } else {
        echo json_encode(["status" => "error", "message" => "Update failed: " . $conn->error]);
    }
} else {
    echo json_encode(["status" => "error", "message" => "Missing required data fields"]);
}

$conn->close();
?>