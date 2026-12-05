document.addEventListener("DOMContentLoaded", () => {

    // Reveal elements smoothly as they enter the screen.
    const revealElements = document.querySelectorAll(".reveal");

    if ("IntersectionObserver" in window) {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) {
                    entry.target.classList.add("visible");
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.12 });

        revealElements.forEach((element) => observer.observe(element));
    } else {
        revealElements.forEach((element) => element.classList.add("visible"));
    }

    // Password visibility toggle.
    document.querySelectorAll(".password-toggle").forEach((button) => {
        button.addEventListener("click", () => {
            const password = button.parentElement.querySelector("input");
            const isHidden = password.type === "password";

            password.type = isHidden ? "text" : "password";
            button.textContent = isHidden ? "Hide" : "Show";
            button.setAttribute(
                "aria-label",
                isHidden ? "Hide password" : "Show password"
            );
        });
    });

    // Basic client-side validation.
    const authForm = document.querySelector("#authForm");

    if (authForm) {
        authForm.addEventListener("submit", (event) => {
            const name = authForm.querySelector('[name="name"]');
            const email = authForm.querySelector('[name="email"]');
            const password = authForm.querySelector('[name="password"]');

            if (name && !name.value.trim()) {
                event.preventDefault();
                alert("Please enter your full name.");
                name.focus();
                return;
            }

            if (email && !email.validity.valid) {
                event.preventDefault();
                alert("Please enter a valid email address.");
                email.focus();
                return;
            }

            if (password && password.value.length < 8 &&
                password.getAttribute("autocomplete") === "new-password") {
                event.preventDefault();
                alert("Your password must contain at least 8 characters.");
                password.focus();
            }
        });
    }

    // Confirm the demo points action.
    const pointsForm = document.querySelector("#pointsForm");

    if (pointsForm) {
        pointsForm.addEventListener("submit", (event) => {
            if (!confirm("Add 10 demonstration points to your account?")) {
                event.preventDefault();
            }
        });
    }

    // Smooth scrolling for internal page links.
    document.querySelectorAll('a[href^="#"]').forEach((link) => {
        link.addEventListener("click", (event) => {
            const targetId = link.getAttribute("href");
            const target = document.querySelector(targetId);

            if (target) {
                event.preventDefault();
                target.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });
            }
        });
    });

    // Fade notification messages after a few seconds.
    document.querySelectorAll(".notice").forEach((notice) => {
        setTimeout(() => {
            notice.style.transition = "opacity .4s ease";
            notice.style.opacity = "0";

            setTimeout(() => notice.remove(), 450);
        }, 5000);
    });

    console.log("EcoReward interface loaded successfully.");
});