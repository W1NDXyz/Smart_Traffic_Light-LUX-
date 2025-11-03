<?php
error_reporting(E_ALL);
ini_set('display_errors', 1);

$host = "localhost";
$user = "root";
$pass = "";
$db = "traffic_dashboard";

$conn = new mysqli($host, $user, $pass, $db);
if($conn->connect_error){
    die(json_encode(['success'=>false,'message'=>'DB connection failed']));
}

$username = $_POST['username'] ?? '';
$password = $_POST['password'] ?? '';

$stmt = $conn->prepare("SELECT password FROM users WHERE username=?");
$stmt->bind_param("s", $username);
$stmt->execute();
$stmt->store_result();

if($stmt->num_rows > 0){
    $stmt->bind_result($hash);
    $stmt->fetch();

    // For testing only: plain text comparison
    if($password === $hash){
        echo json_encode(['success'=>true]);
    } else {
        echo json_encode(['success'=>false,'message'=>'Incorrect password']);
    }
} else {
    echo json_encode(['success'=>false,'message'=>'Username not found']);
}

$stmt->close();
$conn->close();
?>
