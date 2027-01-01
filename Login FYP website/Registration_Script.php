<?php
error_reporting(E_ALL);
ini_set('display_errors', 1);

$host = "localhost";
$user = "root";
$pass = "";
$db = "db_lux";

$conn = new mysqli($host, $user, $pass, $db);
if($conn->connect_error){
    die("DB connection failed: " . $conn->connect_error);
}

// Your desired username and password
$username = "admin";
$plain_password = "admin123";

// Hash the password
$hashed_password = password_hash($plain_password, PASSWORD_DEFAULT);

$stmt = $conn->prepare("INSERT INTO users (username, password) VALUES (?, ?)");
$stmt->bind_param("ss", $username, $hashed_password);

if($stmt->execute()){
    echo "User created successfully! Username: $username, Password: $plain_password";
} else {
    echo "Error: " . $stmt->error;
}

$stmt->close();
$conn->close();
?>