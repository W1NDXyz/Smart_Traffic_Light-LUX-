<?php
session_start(); // ADD THIS
header('Content-Type: application/json');
ob_start();

error_reporting(E_ALL);
ini_set('display_errors', 1);

$host = "localhost";
$user = "root";
$pass = "";
$db = "db_lux";

$conn = new mysqli($host, $user, $pass, $db);
if($conn->connect_error){
    ob_clean();
    die(json_encode(['success'=>false,'message'=>'DB connection failed']));
}

$username = $_POST['username'] ?? '';
$password = $_POST['password'] ?? '';

$stmt = $conn->prepare("SELECT password FROM users WHERE username=?");
$stmt->bind_param("s", $username);
$stmt->execute();
$stmt->store_result();

if($stmt->num_rows > 0){
    $stmt->bind_result($db_password);
    $stmt->fetch();

    if($password === $db_password){
        // ✅ SET SESSION VARIABLE
        $_SESSION['username'] = $username;
        
        ob_clean();
        echo json_encode(['success'=>true]);
    } else {
        ob_clean();
        echo json_encode(['success'=>false,'message'=>'Invalid password']);
    }
} else {
    ob_clean();
    echo json_encode(['success'=>false,'message'=>'User not found']);
}

$stmt->close();
$conn->close();
?>