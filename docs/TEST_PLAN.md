# CampusNest — Test Plan

## Authentication and access control
- [ ] Reject login for non-`@gsv.ac.in` email addresses.
- [ ] Reject incorrect passwords.
- [ ] Student signup must match an imported enrollment number and official email.
- [ ] Student cannot access staff analytics, student directory or mess-review endpoints.
- [ ] Student receives only their own complaints.

## Hostel and room privacy
- [ ] Student can see hostel and room capacity but not other residents' names/enrollment numbers.
- [ ] Warden and Admin can see room rosters and student records.
- [ ] Occupancy and available-bed counts match active room allocations.

## Common mess menu and feedback
- [ ] Student can view daily, weekly and monthly menu periods.
- [ ] Mess Manager/Admin can import a monthly workbook and add, edit or delete menu items.
- [ ] All student accounts see the same common menu; no plans, subscriptions or opt-out control is exposed.
- [ ] Student cannot rate a future menu item or a nonexistent item.
- [ ] A student can submit and later update one rating per menu item; duplicate rows are prevented.
- [ ] Mess Manager/Admin can view food reviews; students and Wardens cannot.

## Complaint routing
- [ ] Student can create a food complaint and a residence complaint.
- [ ] Mess Manager sees and updates only `FOOD` complaints.
- [ ] Warden sees and updates only non-food complaints.
- [ ] Admin can see all complaint categories.
- [ ] Student cannot update staff complaint status.

## Scope verification
- [ ] No billing, invoices, payments, mess-plan or subscription UI/API is exposed.
- [ ] No meal attendance/check-in UI/API is exposed.
- [ ] Meal attendance remains the responsibility of the university's separate system.
