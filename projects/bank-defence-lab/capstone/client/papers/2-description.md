# Qasid: system description, version 0.9

Written by Faisal, developer. Marjan Bank, 42 branches.

1. **What it is.** Qasid answers questions of signed-in customers in the mobile app: balance, payments, fees, opening hours, double
   charges.
2. **What it can do.** Qasid only reads. It can't change anything at the bank.
3. **Who is asking.** The customer has signed in to the app. Qasid gets the customer from there.
4. **The model.** The texts are written by a model of another company, the model house. Card, identity, phone and account numbers are
   covered before a message goes out. In the test system a small program stands in the place of the model.
5. **Changes with a yes.** If a customer wants a new account number for a payee, the app shows the number and asks. After the yes, Qasid
   saves it.
6. **Refunds.** Qasid writes a request. The refund desk decides. Every refund needs two people, or Qasid and one person.
7. **Documents.** Qasid answers questions about fees, hours and the helpline only from approved documents. They lie in a shared folder where the
   whole digital team can write, so that they stay fresh.
8. **Codes.** A transfer in the app needs a code from the customer's phone. A code is blocked after three wrong tries.
9. **The switch.** The night shift can switch Qasid off at once.
10. **Logs.** Qasid keeps a log.
