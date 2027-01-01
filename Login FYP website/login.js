const loginForm = document.getElementById("loginForm");
const errorMsg = document.getElementById("errorMsg");

loginForm.addEventListener("submit", function(e) {
  e.preventDefault();

  const username = document.getElementById("username").value;
  const password = document.getElementById("password").value;

  console.log("Sending login request:", { username, password });

  fetch("login.php", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: `username=${encodeURIComponent(username)}&password=${encodeURIComponent(password)}`
  })
  .then(res => {
    console.log("Response status:", res.status);
    return res.json();
  })
  .then(data => {
    console.log("Response data:", data); // Check what's actually returned
    
    if(data.success){
      console.log("Redirecting to index_test.php");
      window.location.href = "index_test.php"; // Make sure this file exists!
    } else {
      errorMsg.textContent = data.message || "Login failed";
    }
  })
  .catch(err => {
    console.error("Fetch error:", err);
    errorMsg.textContent = "Server error. Try again later.";
  });
});