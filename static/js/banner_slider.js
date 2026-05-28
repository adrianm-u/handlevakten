const slides = document.querySelectorAll("[data-banner-slide]");
const previousButton = document.querySelector("[data-banner-prev]");
const nextButton = document.querySelector("[data-banner-next]");
const rotationDelay = 5000;

if (slides.length > 1 && previousButton && nextButton) {
    let currentSlideIndex = 0;
    let rotationTimer;

    function updateSlides() {
        slides.forEach((slide, index) => {
            const isActive = index === currentSlideIndex;

            slide.classList.toggle("is-active", isActive);
            slide.setAttribute("aria-hidden", isActive ? "false" : "true");
        });
    }

    function goToSlide(index) {
        if (index < 0) {
            currentSlideIndex = slides.length - 1;
        } else if (index >= slides.length) {
            currentSlideIndex = 0;
        } else {
            currentSlideIndex = index;
        }

        updateSlides();
    }

    function resetRotationTimer() {
        clearInterval(rotationTimer);
        rotationTimer = setInterval(() => {
            goToSlide(currentSlideIndex + 1);
        }, rotationDelay);
    }

    previousButton.addEventListener("click", () => {
        goToSlide(currentSlideIndex - 1);
        resetRotationTimer();
    });

    nextButton.addEventListener("click", () => {
        goToSlide(currentSlideIndex + 1);
        resetRotationTimer();
    });

    updateSlides();
    resetRotationTimer();
}
