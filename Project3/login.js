const loginForm = document.getElementById("loginForm");
const errorMsg = document.getElementById("errorMsg");

loginForm.addEventListener("submit", function(e) {
  e.preventDefault();

  const username = document.getElementById("username").value;
  const password = document.getElementById("password").value;

  fetch("login.php", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: `username=${encodeURIComponent(username)}&password=${encodeURIComponent(password)}`
  })
  .then(res => res.json())
  .then(data => {
    if(data.success){
      window.location.href = "index.html"; // redirect to dashboard
    } else {
      errorMsg.textContent = data.message;
    }
  })
  .catch(err => {
    console.error(err);
    errorMsg.textContent = "Server error. Try again later.";
  });
});
