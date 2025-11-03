const forgotForm = document.getElementById("forgotForm");
const forgotMsg = document.getElementById("forgotMsg");

forgotForm.addEventListener("submit", function(e){
  e.preventDefault();
  const email = document.getElementById("email").value;

  fetch("forgot_password.php", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: `email=${encodeURIComponent(email)}`
  })
  .then(res => res.json())
  .then(data => {
    forgotMsg.textContent = data.message;
    forgotMsg.style.color = data.success ? "green" : "red";
  })
  .catch(err => {
    console.error(err);
    forgotMsg.textContent = "Server error. Try again later.";
    forgotMsg.style.color = "red";
  });
});
