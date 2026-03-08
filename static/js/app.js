(function () {
    "use strict";

    function setLoadingState() {
        window.addEventListener("load", function () {
            document.body.classList.remove("app-loading");
        });
    }

    function setupSidebarToggle() {
        var sidebar = document.getElementById("appSidebar");
        var toggle = document.getElementById("sidebarToggle");
        var overlay = document.getElementById("sidebarOverlay");
        if (!sidebar || !toggle || !overlay) {
            return;
        }

        function closeSidebar() {
            sidebar.classList.remove("open");
        }

        toggle.addEventListener("click", function () {
            sidebar.classList.toggle("open");
        });
        overlay.addEventListener("click", closeSidebar);

        window.addEventListener("resize", function () {
            if (window.innerWidth > 991) {
                closeSidebar();
            }
        });
    }

    function setupFormValidation() {
        var forms = document.querySelectorAll(".needs-validation");
        Array.prototype.slice.call(forms).forEach(function (form) {
            form.addEventListener(
                "submit",
                function (event) {
                    if (!form.checkValidity()) {
                        event.preventDefault();
                        event.stopPropagation();
                    }
                    form.classList.add("was-validated");
                },
                false
            );
        });
    }

    function setupPaymentModal() {
        var modalButtons = document.querySelectorAll(".open-payment-modal");
        var paymentForm = document.getElementById("paymentForm");
        var info = document.getElementById("paymentCycleInfo");
        var paymentInput = document.getElementById("paymentAmount");

        modalButtons.forEach(function (button) {
            button.addEventListener("click", function () {
                if (!paymentForm) {
                    return;
                }
                var action = button.getAttribute("data-action");
                var outstanding = button.getAttribute("data-outstanding");
                var outstandingLabel = button.getAttribute("data-outstanding-label");

                paymentForm.setAttribute("action", action);
                if (info) {
                    info.textContent = outstandingLabel || outstanding;
                }
                if (paymentInput) {
                    paymentInput.value = "";
                    paymentInput.setAttribute("max", outstanding);
                }
            });
        });
    }

    function setupTodayCollectionActions() {
        var partialButtons = document.querySelectorAll(".js-partial");
        var markPaidButtons = document.querySelectorAll(".js-mark-paid");

        partialButtons.forEach(function (button) {
            button.addEventListener("click", function () {
                var form = button.closest("form");
                if (!form) {
                    return;
                }
                var input = form.querySelector("input[name='payment_amount']");
                if (!input) {
                    return;
                }
                input.focus();
                input.select();
            });
        });

        markPaidButtons.forEach(function (button) {
            button.addEventListener("click", function () {
                var form = button.closest("form");
                if (!form) {
                    return;
                }
                var input = form.querySelector("input[name='payment_amount']");
                var fullAmount = button.getAttribute("data-full-amount");
                if (input && fullAmount) {
                    input.value = fullAmount;
                }
            });
        });
    }

    function setupExportButton() {
        var button = document.getElementById("exportButton");
        if (!button) {
            return;
        }
        button.addEventListener("click", function () {
            window.print();
        });
    }

    function setupDashboardPieChart() {
        var canvas = document.getElementById("dashboardPieChart");
        if (!canvas || typeof Chart === "undefined") {
            return;
        }

        var values = [
            Number(canvas.getAttribute("data-given") || 0),
            Number(canvas.getAttribute("data-collected") || 0),
            Number(canvas.getAttribute("data-pending") || 0),
            Number(canvas.getAttribute("data-overdue") || 0)
        ];
        var urls = [
            canvas.getAttribute("data-url-given"),
            canvas.getAttribute("data-url-collected"),
            canvas.getAttribute("data-url-pending"),
            canvas.getAttribute("data-url-overdue")
        ];

        var chart = new Chart(canvas, {
            type: "pie",
            data: {
                labels: ["Total Given", "Total Collected", "Total Pending", "Overdue Customers"],
                datasets: [
                    {
                        data: values,
                        backgroundColor: ["#0F766E", "#22C55E", "#F59E0B", "#EF4444"],
                        borderColor: "#ffffff",
                        borderWidth: 2,
                        hoverOffset: 10
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "bottom",
                        labels: {
                            usePointStyle: true,
                            boxWidth: 10
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function (ctx) {
                                return ctx.label + ": " + ctx.formattedValue;
                            }
                        }
                    }
                },
                onClick: function (_evt, elements) {
                    if (!elements.length) {
                        return;
                    }
                    var idx = elements[0].index;
                    if (urls[idx]) {
                        window.location.href = urls[idx];
                    }
                },
                onHover: function (_evt, elements) {
                    chart.canvas.style.cursor = elements.length ? "pointer" : "default";
                }
            }
        });
    }

    setLoadingState();
    setupSidebarToggle();
    setupFormValidation();
    setupPaymentModal();
    setupTodayCollectionActions();
    setupDashboardPieChart();
    setupExportButton();
})();
