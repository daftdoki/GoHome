/* GoHome — client-side behaviour for the directory page.
 *
 * The design standard's picker.js handles the palette and mode; this
 * script keeps a category's link from toggling its <details>.
 */
(function () {
    "use strict";

    /* ------------------------------------------------------------------ */
    /* Category links — prevent toggle when clicking the navigation link  */
    /* ------------------------------------------------------------------ */
    var categoryLinks = document.querySelectorAll(".category-link");
    for (var i = 0; i < categoryLinks.length; i++) {
        categoryLinks[i].addEventListener("click", function (e) {
            e.stopPropagation();
        });
    }
})();
