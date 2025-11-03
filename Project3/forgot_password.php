<?php
error_reporting(E_ALL);
ini_set('display_errors', 1);

$host = "localhost";
$user = "root";
$pass = "";
$db   = "traffic_dashboard";

$conn = new mysqli($host, $user, $pass, $db);
if ($conn->connect_error) {
    echo json_encode(['success'=>false,'message'=>'DB connection failed']);
    exit;
}

$email = $_POST['email'] ?? '';
if (!$email) {
    echo json_encode(['success'=>false,'message'=>'Please enter your email']);
    exit;
}

$stmt = $conn->prepare("SELECT * FROM users WHERE email=?");
$stmt->bind_param("s", $email);
$stmt->execute();
$result = $stmt->get_result();

if ($result->num_rows > 0) {
    // In real app, send email here. For testing, just respond success
    echo json_encode(['success'=>true,'message'=>'A reset link has been sent to your email.']);
} else {
    echo json_encode(['success'=>false,'message'=>'Email not found in database']);
}
?>
