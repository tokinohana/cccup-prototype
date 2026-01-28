document.addEventListener('DOMContentLoaded', () => {
    const burger = document.querySelector('.nav__burger');
    const mobileMenu = document.querySelector('.nav__container--mobile');
    const navLinks = document.querySelectorAll('.nav__item a');

    // Lock/unlock body scroll
    const toggleBodyScroll = (disable) => {
        if (disable) {
            document.body.style.overflow = 'hidden';
        } else {
            document.body.style.overflow = '';
        }
    };

    // Toggle mobile menu
    burger.addEventListener('click', () => {
        const isOpen = mobileMenu.classList.toggle('show');
        burger.classList.toggle('active', isOpen);
        toggleBodyScroll(isOpen);
    });

    // Close menu when clicking outside
    document.addEventListener('click', (e) => {
        if (
            mobileMenu.classList.contains('show') &&
            !mobileMenu.contains(e.target) &&
            !burger.contains(e.target)
        ) {
            mobileMenu.classList.remove('show');
            burger.classList.remove('active');
            toggleBodyScroll(false);
        }
    });

    // Handle window resize
    window.addEventListener('resize', () => {
        if (window.innerWidth > 992) {
            mobileMenu.classList.remove('show');
            burger.classList.remove('active');
            toggleBodyScroll(false);
        }
    });

    // Add active class to current page
    const currentPath = window.location.pathname;
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        }
    });
});
