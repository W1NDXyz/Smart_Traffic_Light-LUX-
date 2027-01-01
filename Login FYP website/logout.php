<?php
// Delete the cookie and redirect to login
setcookie('username', '', time() - 3600);
header("Location: login.php");
exit();
?>
