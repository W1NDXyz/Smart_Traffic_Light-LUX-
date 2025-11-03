<?php
// === receive_data1.php ===
// This script receives JSON from Raspberry Pi (via push_data.py) 
// and saves it into MySQL (finaldatabase).

header("Access-Control-Allow-Origin: *");
header("Content-Type: application/json; charset=UTF-8");

// === 1. Connect to XAMPP MySQL ===
$servername = "localhost";
$username = "root";
$password = ""; // Change if your MySQL has a password
$dbname = "finaldatabase";

$conn = new mysqli($servername, $username, $password, $dbname);

// Check connection
if ($conn->connect_error) {
    http_response_code(500);
    echo json_encode(["status" => "error", "message" => "Database connection failed"]);
    exit();
}

// === 2. Get and decode incoming JSON ===
$rawData = file_get_contents("php://input");
$data = json_decode($rawData, true);

if (!$data) {
    http_response_code(400);
    echo json_encode(["status" => "error", "message" => "Invalid JSON data"]);
    exit();
}

// === 3. Expected data structure ===
// Example JSON:
// {
//   "traffic_light_status": [
//       {"light_color": "green", "vehicle_count": 5, "lane_direction": "north"}
//   ],
//   "emergency_vehicle_counts": {
//       "ambulance_count": 1,
//       "bomba_count": 0,
//       "police_count": 1,
//       "total_count": 2
//   },
//   "emergency_logs": [
//       {"vehicle_type": "ambulance", "direction": "north", "status": "detected"},
//       {"vehicle_type": "police", "direction": "west", "status": "processed"}
//   ],
//   "current_traffic_lights": [
//       {"lane": "north", "light_color": "green", "cycle_running": true},
//       {"lane": "south", "light_color": "red", "cycle_running": true}
//   ]
// }

date_default_timezone_set('Asia/Kuala_Lumpur');
$timestamp = date("Y-m-d H:i:s");

// === 4. Insert into traffic_light_status ===
if (isset($data["traffic_light_status"]) && is_array($data["traffic_light_status"])) {
    foreach ($data["traffic_light_status"] as $row) {
        $light = $conn->real_escape_string($row["light_color"] ?? "off");
        $count = intval($row["vehicle_count"] ?? 0);
        $lane = $conn->real_escape_string($row["lane_direction"] ?? "north");

        $conn->query("INSERT INTO traffic_light_status (light_color, vehicle_count, lane_direction, timestamp)
                      VALUES ('$light', $count, '$lane', '$timestamp')");
    }
}

// === 5. Insert into emergency_vehicle_counts ===
if (isset($data["emergency_vehicle_counts"])) {
    $amb = intval($data["emergency_vehicle_counts"]["ambulance_count"] ?? 0);
    $bom = intval($data["emergency_vehicle_counts"]["bomba_count"] ?? 0);
    $pol = intval($data["emergency_vehicle_counts"]["police_count"] ?? 0);
    $tot = intval($data["emergency_vehicle_counts"]["total_count"] ?? ($amb + $bom + $pol));

    $conn->query("INSERT INTO emergency_vehicle_counts 
                  (ambulance_count, bomba_count, police_count, total_count, timestamp)
                  VALUES ($amb, $bom, $pol, $tot, '$timestamp')");
}

// === 6. Insert into emergency_logs ===
if (isset($data["emergency_logs"]) && is_array($data["emergency_logs"])) {
    foreach ($data["emergency_logs"] as $log) {
        $type = $conn->real_escape_string($log["vehicle_type"] ?? "unknown");
        $dir  = $conn->real_escape_string($log["direction"] ?? "north");
        $stat = $conn->real_escape_string($log["status"] ?? "detected");

        $conn->query("INSERT INTO emergency_logs (vehicle_type, direction, status, timestamp)
                      VALUES ('$type', '$dir', '$stat', '$timestamp')");
    }
}

// === 7. Update current_traffic_lights ===
if (isset($data["current_traffic_lights"]) && is_array($data["current_traffic_lights"])) {
    foreach ($data["current_traffic_lights"] as $laneData) {
        $lane = $conn->real_escape_string($laneData["lane"] ?? "north");
        $light = $conn->real_escape_string($laneData["light_color"] ?? "red");
        $cycle = isset($laneData["cycle_running"]) ? (int)$laneData["cycle_running"] : 1;

        $conn->query("UPDATE current_traffic_lights 
                      SET light_color = '$light', cycle_running = $cycle 
                      WHERE lane = '$lane'");
    }
}

// === 8. Send response ===
echo json_encode(["status" => "success", "message" => "Data inserted successfully"]);

$conn->close();
?>
