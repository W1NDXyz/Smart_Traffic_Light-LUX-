<?php
session_start();
if(!isset($_SESSION['username'])){
    header("Location: login.html"); // Change this to your actual login page
    exit;
}
?>
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Smart Traffic Dashboard</title>
<link rel="stylesheet" href="login.css">
</head>
<body>
<div style="max-width:900px;margin:40px auto;padding:24px;background:#0b0b0b;border-radius:12px;color:#fff;font-family:Poppins,sans-serif">
<h1 style="font-family:Orbitron;color:#00ff80;margin:0 0 8px">🚦 Smart Traffic Dashboard</h1>
<p>Welcome, <strong><?php echo htmlspecialchars($_SESSION['username']); ?></strong></p>
<p><a href="logout.php" style="color:#ff6b6b;text-decoration:none;font-weight:600">Logout</a></p>
</div>
</body>
</html>
