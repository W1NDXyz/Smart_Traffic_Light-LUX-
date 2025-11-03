<?php
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

$servername = "localhost";
$username = "root";
$password = "";
$dbname = "finaldatabase";

$conn = new mysqli($servername, $username, $password, $dbname);
if ($conn->connect_error) {
    die(json_encode(["status" => "error", "message" => "DB connection failed"]));
}

// Get latest 10 records
$sql = "SELECT id, ambulance_count, bomba_count, police_count, total_count, timestamp 
        FROM emergency_vehicle_counts 
        ORDER BY timestamp DESC LIMIT 10";
$result = $conn->query($sql);

$records = [];
while($row = $result->fetch_assoc()) {
    $records[] = $row;
}

echo json_encode([
    "status" => "success",
    "records" => $records
]);

$conn->close();
?>