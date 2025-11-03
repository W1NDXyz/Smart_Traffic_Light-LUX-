<?php
header('Content-Type: application/json');

// === Database configuration ===
$host = "localhost";
$user = "root";
$pass = ""; // your MySQL password
$db   = "smarttraffic";

// Create connection
$conn = new mysqli($host, $user, $pass, $db);
if ($conn->connect_error) {
    echo json_encode(["status"=>"error","message"=>"DB connection failed: ".$conn->connect_error]);
    exit;
}

// === Get latest totals ===
$totals_result = $conn->query("SELECT * FROM traffic_totals ORDER BY id DESC LIMIT 1");
$totals = $totals_result ? $totals_result->fetch_assoc() : null;

// === Get last 5 events ===
$events_result = $conn->query("SELECT * FROM vehicle_logs ORDER BY id DESC LIMIT 5");
$events = [];
if($events_result){
    while($row = $events_result->fetch_assoc()){
        $events[] = $row;
    }
}

// === Return JSON ===
echo json_encode([
    "status" => "ok",
    "totals" => $totals,
    "events" => $events
]);

$conn->close();
?>
