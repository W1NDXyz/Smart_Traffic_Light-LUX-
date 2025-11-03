<?php
header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

// 模拟数据测试
echo json_encode([
    "success" => true,
    "ambulance" => 5,
    "police" => 3, 
    "fire_truck" => 2,
    "total" => 10,
    "last_detection" => "2025-11-03 10:30:00",
    "current_date" => "2025-11-03",
    "session_start" => "2025-11-03 09:00:00"
]);
?>
