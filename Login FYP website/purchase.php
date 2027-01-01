<?php
// Check if the user is logged in using the cookie
if (!isset($_COOKIE['username'])) {
    header("Location: login.php");
    exit();
}

// Retrieve username from cookie
$username = htmlspecialchars($_COOKIE['username']);

// Array of items and prices
$items = [
    "Notebook" => 3.50,
    "Pencil" => 1.00,
    "Eraser" => 0.80,
    "Ruler" => 2.00,
    "Pen" => 1.50,
    "Marker" => 2.50,
    "Glue" => 3.00,
    "Scissors" => 4.50
];

// Initialize totals
$total = 0;
$discount = 0;
$final_total = 0;
$message = "";

// Function for validation
function is_valid_quantity($qty) {
    return is_numeric($qty) && $qty >= 0;
}

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    foreach ($items as $name => $price) {
        $qty = $_POST[str_replace(' ', '_', $name)];
        if (!is_valid_quantity($qty)) {
            $message = "Please enter valid quantity numbers.";
            break;
        }
    }
    

    if ($message === "") {
        foreach ($items as $name => $price) {
            $qty = $_POST[str_replace(' ', '_', $name)];
            $total += $qty * $price;
        }

        // Discount based on total
        if ($total > 50) {
            $discount = 0.20;
        } elseif ($total > 30) {
            $discount = 0.15;
        } elseif ($total > 10) {
            $discount = 0.10;
        } else {
            $discount = 0.05;
        }

        $final_total = $total - ($total * $discount);
        $message = "Purchase calculated successfully.";
    }
}

?>

<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Purchase Calculator</title>
<style>
body { font-family: Arial; margin: 30px; }
table, th, td { border: 1px solid black; border-collapse: collapse; padding: 6px; }
th { background-color: #f2f2f2; }
button { padding: 8px 12px; margin-top: 10px; }
</style>
</head>
<body>
<h2>Welcome, <?= $username ?>!</h2>
<h3>Purchase Calculator (8 Items)</h3>

<form method="POST">
<table>
<tr><th>Item</th><th>Price (RM)</th><th>Quantity</th></tr>
<?php foreach ($items as $name => $price): ?>
<tr>
  <td><?= $name ?></td>
  <td><?= number_format($price, 2) ?></td>
  <td><input type="number" name="<?= str_replace(' ', '_', $name) ?>" value="0" min="0"></td>
</tr>
<?php endforeach; ?>
</table>
<button type="submit">Calculate Total</button>
</form>

<p><?= $message ?></p>

<?php if ($final_total > 0): ?>
<hr>
<h4>🧾 Receipt for <?= $username ?></h4>
<p>Total Purchase: RM <?= number_format($total, 2) ?></p>
<p>Discount (<?= $discount * 100 ?> %): RM <?= number_format($total * $discount, 2) ?></p>
<p><strong>Final Total: RM <?= number_format($final_total, 2) ?></strong></p>
<?php endif; ?>

<form method="POST" action="logout.php">
    <button type="submit">Logout</button>
</form>
</body>
</html>
