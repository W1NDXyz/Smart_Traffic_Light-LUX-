<?php
header('Content-Type: application/json');

$test_password = "admin123";

// First, create a hash (like you would during registration)
$hash = password_hash($test_password, PASSWORD_DEFAULT);
echo "Hash created: " . $hash . "\n\n";

// Now verify it works
if (password_verify($test_password, $hash)) {
    echo "✅ SUCCESS: Password verification works!";
} else {
    echo "❌ FAILED: Password verification broken";
}
?>
