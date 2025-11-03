<?php
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

$servername = "localhost";
$username = "root";
$password = "";
$dbname = "finaldatabase";

$conn = new mysqli($servername, $username, $password, $dbname);
if ($conn->connect_error) {
    die(json_encode(["success" => false, "error" => "DB连接失败"]));
}

// 简化：假设所有信号灯都是绿色（自动模式）
// 或者你可以从其他表获取真实状态
$lights = [
    ["lane" => "north", "color" => "green"],
    ["lane" => "south", "color" => "red"], 
    ["lane" => "east", "color" => "red"],
    ["lane" => "west", "color" => "red"]
];

echo json_encode([
    "success" => true,
    "lights" => $lights,
    "cycle_running" => true
]);

$conn->close();
?>