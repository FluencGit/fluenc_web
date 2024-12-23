document.addEventListener("DOMContentLoaded", function() {
    const paidIndField = document.getElementById('id_paid_ind');  
    const paymentAmountField = document.getElementById('id_payment_amount');  
    const stuOnboardField = document.getElementById('id_stu_onboard');
    const paymentTypeField = document.getElementById('id_payment_type');
    const form = document.querySelector('form');

    const notPaidOption = paidIndField.querySelector('option[value="np"]');


    function toggleFields() {
        const isPaid = paidIndField.value === 'pp';  // Check if paid
        const paymentAmount = parseFloat(paymentAmountField.value);
        const isOnboardEmpty = !stuOnboardField.value;  // True if stu_onboard is null

        // Logic to show and disable payment_type options
        const cashOption = paymentTypeField.querySelector('option[value="cash"]');
        const chequeNetbankingOption = paymentTypeField.querySelector('option[value="cheque_netbanking"]');
        const razorpayOption = paymentTypeField.querySelector('option[value="razorpay"]');
        const noneOption = paymentTypeField.querySelector('option[value="none"]');
        const scannerOption = paymentTypeField.querySelector('option[value="scanner"]');

        // Disable payment_amount field if paid_ind is not "pp"
        if (!isPaid) {
            paymentAmountField.setAttribute('disabled', 'disabled'); // Disable payment amount field
            paymentAmountField.value = ''; // Clear the payment amount
            
        } else {
            paymentAmountField.removeAttribute('disabled'); // Enable payment amount field
        }
        if (isPaid) {
            notPaidOption.disabled = true
            if (isOnboardEmpty) {

                if (paymentTypeField.value=="razorpay") {
                    // Set payment type to Razorpay if razorpay_payment_id exists
                    paymentTypeField.value = 'razorpay';
                    cashOption.disabled = true;
                    chequeNetbankingOption.disabled = true;
                    razorpayOption.disabled = false;
                    noneOption.disabled = true;
                    paymentAmountField.disabled=true;
                    scannerOption.disabled = true;
                }else if (paymentTypeField.value=="scanner") {
                    // Set payment type to Razorpay if razorpay_payment_id exists
                    paymentTypeField.value = 'scanner';
                    cashOption.disabled = true;
                    chequeNetbankingOption.disabled = true;
                    razorpayOption.disabled = true;
                    noneOption.disabled = true;
                    paymentAmountField.disabled=true;
                    scannerOption.disabled= false
                } else {
                    // Otherwise, show only 'Cash' option
                    paymentTypeField.value = 'cash';
                    cashOption.disabled = false;
                    chequeNetbankingOption.disabled = true;
                    razorpayOption.disabled = true;
                    noneOption.disabled = true;
                    scannerOption.disabled = true;
                }
            } else {
                // If stu_onboard has some value, set to cheque/netbanking
                paymentAmountField.setAttribute('disabled', 'disabled'); // Disable payment amount field
                paymentTypeField.value = 'cheque_netbanking'; // Default to cheque/netbanking
                cashOption.disabled = true;
                chequeNetbankingOption.disabled = false;
                razorpayOption.disabled = true;
                noneOption.disabled = true;
                scannerOption.disabled = true;
            }
        } else {
            // If not paid, reset payment_type field and options
            paymentTypeField.value = 'none'; // Reset to none
            cashOption.disabled = false;
            chequeNetbankingOption.disabled = false;
            razorpayOption.disabled = false;
            noneOption.disabled = false;
            scannerOption.disabled = true;
        }
    }

    // Enable payment_type before form submission so its value is sent
    form.addEventListener('submit', function() {
        paymentAmountField.removeAttribute('disabled'); 
        paymentTypeField.removeAttribute('disabled');
    });

    // Initial toggle of fields based on current state
    toggleFields();

    // Add event listeners for field changes
    paidIndField.addEventListener('change', toggleFields);
    paymentAmountField.addEventListener('input', toggleFields);
    stuOnboardField.addEventListener('change', toggleFields);
});
