<?php
$host = "localhost";
$user = "root";
$pass = "";
$db = "db_lux";

$conn = new mysqli($host, $user, $pass, $db);
if($conn->connect_error){
    die("DB connection failed: " . $conn->connect_error);
}

// Check if users table exists
$result = $conn->query("SHOW TABLES LIKE 'users'");
if($result->num_rows > 0) {
    echo "✅ Users table exists!<br>";
    
    // Show all users
    $users = $conn->query("SELECT username, password FROM users");
    while($user = $users->fetch_assoc()) {
        echo "User: " . $user['username'] . " | Pass: " . $user['password'] . "<br>";
    }
} else {
    echo "❌ Users table NOT found!";
}

$conn->close();
?>