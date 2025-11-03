<?php
error_reporting(E_ALL);
ini_set('display_errors', 1);
?>

<?php
$host = "localhost";
$user = "root";
$pass = "";
$db = "emergency_system";

$conn = new mysqli($host, $user, $pass, $db);
if ($conn->connect_error) {
    die("Connection failed: " . $conn->connect_error);
}

// Example: Vehicle detected
$vehicle_type = "Police"; // Ambulance, Police, Fire Truck
$description = "Traffic incident response";

// Determine shift
$hour = date("H");
$shift = ($hour >= 6 && $hour < 18) ? "Day" : "Night";
$date = date("Y-m-d");

// Insert into emergency_log
$stmt = $conn->prepare("INSERT INTO emergency_log (vehicle_type, shift, description) VALUES (?, ?, ?)");
$stmt->bind_param("sss", $vehicle_type, $shift, $description);
$stmt->execute();

// Update daily_summary
// Check if today's record exists
$result = $conn->query("SELECT * FROM daily_summary WHERE date='$date'");
if($result->num_rows > 0){
    // Update counts
    if($shift == "Day"){
        $conn->query("UPDATE daily_summary SET total_vehicles = total_vehicles + 1, day_{$vehicle_type} = day_{$vehicle_type} + 1 WHERE date='$date'");
    } else {
        $conn->query("UPDATE daily_summary SET total_vehicles = total_vehicles + 1, night_{$vehicle_type} = night_{$vehicle_type} + 1 WHERE date='$date'");
    }
} else {
    // Insert new row
    $day_ambulance = $day_police = $day_fire_truck = 0;
    $night_ambulance = $night_police = $night_fire_truck = 0;

    if($shift == "Day"){
        ${"day_".$vehicle_type} = 1;
    } else {
        ${"night_".$vehicle_type} = 1;
    }

    $conn->query("INSERT INTO daily_summary (date, total_vehicles, day_ambulance, day_police, day_fire_truck, night_ambulance, night_police, night_fire_truck)
                  VALUES ('$date', 1, $day_ambulance, $day_police, $day_fire_truck, $night_ambulance, $night_police, $night_fire_truck)");
}

$stmt->close();
$conn->close();
echo "Data recorded successfully for shift: $shift, vehicle: $vehicle_type";

?>
