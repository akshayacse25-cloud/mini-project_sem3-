import datetime
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone

from accounts.models import Profile, CustomerPreference
from halls.models import Organisation, Location, Amenity, Hall, SeatingArrangement
from bookings.models import Booking, Invoice
from vendors.models import VendorProfile, ServicePackage, VendorEnquiry, Cart, CartItem


class Command(BaseCommand):
    help = 'Seed the database with demo users, venues, vendors, bookings, and invoices.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Clearing previous demo records..."))

        # Clean in reverse dependency order
        CartItem.objects.all().delete()
        Cart.objects.all().delete()
        VendorEnquiry.objects.all().delete()
        Invoice.objects.all().delete()
        Booking.objects.all().delete()
        ServicePackage.objects.all().delete()
        VendorProfile.objects.all().delete()
        SeatingArrangement.objects.all().delete()
        Hall.objects.all().delete()
        Amenity.objects.all().delete()
        Location.objects.all().delete()
        Organisation.objects.all().delete()
        CustomerPreference.objects.all().delete()
        Profile.objects.all().delete()
        User.objects.all().delete()

        self.stdout.write(self.style.NOTICE("Creating demo users..."))

        def create_user(username, email, password, first_name, last_name, role, city="Mumbai", state="Maharashtra", phone="+91-9876543210", is_staff=False, is_superuser=False):
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                is_staff=is_staff,
                is_superuser=is_superuser,
            )
            # Profile is auto-created by signal or get_or_create
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.role = role
            profile.city = city
            profile.state = state
            profile.phone = phone
            profile.save()
            return user, profile

        # Required Demo Accounts
        admin_user, _ = create_user(
            "admin@hallbooking.com", "admin@hallbooking.com", "AdminPass123!",
            "Rajesh", "Sharma", "admin", "Mumbai", "Maharashtra", "+91-9811100001",
            is_staff=True, is_superuser=True
        )

        owner_user, _ = create_user(
            "owner@grandpalace.com", "owner@grandpalace.com", "OwnerPass123!",
            "Vikram", "Singhania", "tenant_owner", "Mumbai", "Maharashtra", "+91-9822200002"
        )

        manager_user, manager_profile = create_user(
            "manager@grandpalace.com", "manager@grandpalace.com", "ManagerPass123!",
            "Priya", "Deshmukh", "tenant_manager", "Mumbai", "Maharashtra", "+91-9833300003"
        )

        cust_user, _ = create_user(
            "customer@example.com", "customer@example.com", "CustomerPass123!",
            "Ananya", "Iyer", "customer", "Mumbai", "Maharashtra", "+91-9844400004"
        )

        vendor_user, _ = create_user(
            "vendor@royaldecor.com", "vendor@royaldecor.com", "VendorPass123!",
            "Rohan", "Mehta", "vendor", "Mumbai", "Maharashtra", "+91-9855500005"
        )

        # Additional Accounts
        delhi_owner, _ = create_user(
            "owner@starevents.com", "owner@starevents.com", "OwnerPass123!",
            "Suresh", "Patel", "tenant_owner", "Delhi", "Delhi", "+91-9866600006"
        )

        suspended_owner, _ = create_user(
            "owner@suspended.com", "owner@suspended.com", "OwnerPass123!",
            "Deepak", "Kumar", "tenant_owner", "Bangalore", "Karnataka", "+91-9877700007"
        )

        vendor_photo, _ = create_user(
            "vendor@shutterbugs.com", "vendor@shutterbugs.com", "VendorPass123!",
            "Meera", "Nair", "vendor", "Mumbai", "Maharashtra", "+91-9888800008"
        )

        vendor_cater, _ = create_user(
            "vendor@tastyfeasts.com", "vendor@tastyfeasts.com", "VendorPass123!",
            "Arun", "Krishnan", "vendor", "Mumbai", "Maharashtra", "+91-9899900009"
        )

        vendor_dj, _ = create_user(
            "vendor@beatsound.com", "vendor@beatsound.com", "VendorPass123!",
            "Kabir", "Khan", "vendor", "Mumbai", "Maharashtra", "+91-9810100010"
        )

        # Customer Preference
        CustomerPreference.objects.create(
            customer=cust_user,
            preferred_city="Mumbai",
            preferred_state="Maharashtra",
            min_budget=Decimal("50000"),
            max_budget=Decimal("250000"),
            min_guests=150,
            max_guests=800,
            preferred_hall_type="indoor",
            weight_budget=25,
            weight_capacity=20,
            weight_proximity=20,
            weight_amenities=20,
            weight_ratings=15,
        )

        self.stdout.write(self.style.NOTICE("Creating organisations and locations..."))

        # Organisation 1: Grand Palace Hospitality
        org_grand = Organisation.objects.create(
            name="Grand Palace Hospitality",
            owner=owner_user,
            description="Luxury banquet halls and conventions offering royal Indian hospitality and modern elegance.",
            email="contact@grandpalace.com",
            phone="+91-22-26401122",
            website="https://grandpalace.example.com",
            status="active",
            plan="professional",
        )

        # Link Tenant Manager to Organisation
        manager_profile.managed_organisation = org_grand
        manager_profile.save()

        # Organisation 2: Star Convention & Banquets
        org_star = Organisation.objects.create(
            name="Star Convention & Banquets",
            owner=delhi_owner,
            description="Premium metropolitan venue spaces designed for weddings, exhibitions, and corporate summits.",
            email="info@starevents.com",
            phone="+91-11-45601133",
            website="https://starevents.example.com",
            status="active",
            plan="starter",
        )

        # Organisation 3: Bangalore Heritage Venues (Suspended to demonstrate Admin controls)
        org_suspended = Organisation.objects.create(
            name="Bangalore Heritage Venues",
            owner=suspended_owner,
            description="Historic gardens and heritage structures.",
            email="support@bangaloreheritage.example.com",
            phone="+91-80-23456789",
            website="https://bangaloreheritage.example.com",
            status="suspended",
            suspension_reason="Multiple unresolved customer refund complaints and regulatory compliance audit pending.",
            suspended_at=timezone.now() - datetime.timedelta(days=12),
            plan="starter",
        )

        # Locations for Grand Palace
        loc_bandra = Location.objects.create(
            organisation=org_grand,
            name="Grand Palace - Bandra West",
            address="78, Linking Road, Bandra West",
            city="Mumbai",
            state="Maharashtra",
            pincode="400050",
            is_active=True,
        )

        loc_juhu = Location.objects.create(
            organisation=org_grand,
            name="Grand Palace - Juhu Seaside",
            address="15, JVPD Scheme, Juhu Beach Road",
            city="Mumbai",
            state="Maharashtra",
            pincode="400049",
            is_active=True,
        )

        # Locations for Star
        loc_cp = Location.objects.create(
            organisation=org_star,
            name="Star Grand - Connaught Place",
            address="Block B, Inner Circle, Connaught Place",
            city="Delhi",
            state="Delhi",
            pincode="110001",
            is_active=True,
        )

        # Location for Suspended Org
        loc_blr = Location.objects.create(
            organisation=org_suspended,
            name="Palace Grounds South Wing",
            address="Jayamahal Main Road, Armane Nagar",
            city="Bangalore",
            state="Karnataka",
            pincode="560006",
            is_active=True,
        )

        self.stdout.write(self.style.NOTICE("Creating amenities..."))

        amenities_data = [
            ("Air Conditioning", "fa-snowflake"),
            ("Wi-Fi Internet", "fa-wifi"),
            ("Valet Parking", "fa-car"),
            ("Power Backup / Generator", "fa-bolt"),
            ("Stage & Audio Setup", "fa-microphone"),
            ("Bridal Suite & Green Room", "fa-female"),
            ("In-House Catering Kitchen", "fa-utensils"),
            ("Dance Floor & DJ Lighting", "fa-music"),
            ("Lawn / Open Garden", "fa-tree"),
            ("Projector & AV Screens", "fa-tv"),
            ("CCTV Surveillance", "fa-video"),
            ("Wheelchair Accessible", "fa-wheelchair"),
        ]

        amenity_objs = {}
        for name, icon in amenities_data:
            am, _ = Amenity.objects.get_or_create(name=name, defaults={"icon": icon})
            amenity_objs[name] = am

        self.stdout.write(self.style.NOTICE("Creating halls..."))

        # Hall 1: Grand Ballroom
        h1 = Hall.objects.create(
            organisation=org_grand,
            location=loc_bandra,
            name="The Imperial Ballroom",
            description="A magnificent pillar-less ballroom adorned with crystal chandeliers, acoustic ceiling, and marble flooring. Ideal for lavish wedding receptions, royal sangeets, and marquee corporate galas.",
            hall_type="indoor",
            capacity_min=200,
            capacity_max=1200,
            status="published",
            base_price_weekday=Decimal("150000.00"),
            base_price_weekend=Decimal("210000.00"),
            hourly_rate=Decimal("25000.00"),
            cleaning_fee=Decimal("7500.00"),
            security_deposit=Decimal("50000.00"),
            gst_rate=Decimal("18.00"),
            parking_charge=Decimal("5000.00"),
            generator_charge=Decimal("10000.00"),
            cancellation_policy="Full refund if cancelled 45 days prior to event date. 50% refund between 15-44 days. No refund within 14 days of event.",
            rating=Decimal("4.85"),
            review_count=124,
            event_types="wedding,reception,anniversary,conference",
        )
        h1.amenities.set([
            amenity_objs["Air Conditioning"],
            amenity_objs["Wi-Fi Internet"],
            amenity_objs["Valet Parking"],
            amenity_objs["Power Backup / Generator"],
            amenity_objs["Stage & Audio Setup"],
            amenity_objs["Bridal Suite & Green Room"],
            amenity_objs["Dance Floor & DJ Lighting"],
            amenity_objs["In-House Catering Kitchen"],
        ])

        # Hall 2: Juhu Seafront Lawn
        h2 = Hall.objects.create(
            organisation=org_grand,
            location=loc_juhu,
            name="Seaside Palm Garden",
            description="Exquisite beach-facing lush manicured lawn offering panoramic Arabian sea views and golden sunset backdrops. Perfect for outdoor destination weddings and gala cocktail dinners.",
            hall_type="outdoor",
            capacity_min=150,
            capacity_max=900,
            status="published",
            base_price_weekday=Decimal("120000.00"),
            base_price_weekend=Decimal("175000.00"),
            hourly_rate=Decimal("20000.00"),
            cleaning_fee=Decimal("6000.00"),
            security_deposit=Decimal("40000.00"),
            gst_rate=Decimal("18.00"),
            parking_charge=Decimal("4000.00"),
            generator_charge=Decimal("12000.00"),
            cancellation_policy="70% refund up to 30 days before event. 30% refund up to 10 days before event.",
            rating=Decimal("4.75"),
            review_count=98,
            event_types="wedding,reception,birthday,anniversary",
        )
        h2.amenities.set([
            amenity_objs["Valet Parking"],
            amenity_objs["Power Backup / Generator"],
            amenity_objs["Stage & Audio Setup"],
            amenity_objs["Lawn / Open Garden"],
            amenity_objs["Bridal Suite & Green Room"],
        ])

        # Hall 3: Pearl Conference & Banquet
        h3 = Hall.objects.create(
            organisation=org_grand,
            location=loc_bandra,
            name="Pearl Conference & Banquet Hall",
            description="Sophisticated contemporary venue outfitted with motorized projector screens, surround sound, and dimmable mood lighting. Tailored for corporate summits, awards nights, and intimate receptions.",
            hall_type="indoor",
            capacity_min=50,
            capacity_max=350,
            status="published",
            base_price_weekday=Decimal("50000.00"),
            base_price_weekend=Decimal("75000.00"),
            hourly_rate=Decimal("9000.00"),
            cleaning_fee=Decimal("3500.00"),
            security_deposit=Decimal("20000.00"),
            gst_rate=Decimal("18.00"),
            parking_charge=Decimal("2500.00"),
            generator_charge=Decimal("5000.00"),
            cancellation_policy="Full refund if cancelled 15 days in advance. 50% refund up to 7 days in advance.",
            rating=Decimal("4.60"),
            review_count=67,
            event_types="conference,exhibition,birthday,anniversary",
        )
        h3.amenities.set([
            amenity_objs["Air Conditioning"],
            amenity_objs["Wi-Fi Internet"],
            amenity_objs["Projector & AV Screens"],
            amenity_objs["Power Backup / Generator"],
            amenity_objs["Wheelchair Accessible"],
        ])

        # Hall 4: Royal Court & Terrace
        h4 = Hall.objects.create(
            organisation=org_grand,
            location=loc_bandra,
            name="Royal Court & Terrace Pavilion",
            description="Combined indoor banquet suite flowing effortlessly onto an open-air terrace garden. Gives guests the best of air-conditioned dining and starry-sky cocktail mingling.",
            hall_type="combined",
            capacity_min=100,
            capacity_max=600,
            status="published",
            base_price_weekday=Decimal("95000.00"),
            base_price_weekend=Decimal("140000.00"),
            hourly_rate=Decimal("16000.00"),
            cleaning_fee=Decimal("5000.00"),
            security_deposit=Decimal("30000.00"),
            gst_rate=Decimal("18.00"),
            parking_charge=Decimal("3000.00"),
            generator_charge=Decimal("8000.00"),
            cancellation_policy="50% refund up to 20 days prior to event date.",
            rating=Decimal("4.70"),
            review_count=82,
            event_types="wedding,reception,birthday,exhibition",
        )
        h4.amenities.set([
            amenity_objs["Air Conditioning"],
            amenity_objs["Valet Parking"],
            amenity_objs["Power Backup / Generator"],
            amenity_objs["Lawn / Open Garden"],
            amenity_objs["Stage & Audio Setup"],
        ])

        # Hall 5: Delhi Imperial Hall
        h5 = Hall.objects.create(
            organisation=org_star,
            location=loc_cp,
            name="Star Rajwada Hall",
            description="Regal heritage ambiance featuring traditional jharokha architecture, modern acoustic design, and central Connaught Place accessibility.",
            hall_type="indoor",
            capacity_min=100,
            capacity_max=700,
            status="published",
            base_price_weekday=Decimal("80000.00"),
            base_price_weekend=Decimal("120000.00"),
            hourly_rate=Decimal("14000.00"),
            cleaning_fee=Decimal("4500.00"),
            security_deposit=Decimal("25000.00"),
            gst_rate=Decimal("18.00"),
            parking_charge=Decimal("3000.00"),
            generator_charge=Decimal("6000.00"),
            cancellation_policy="Standard cancellation: 60% refund up to 30 days prior.",
            rating=Decimal("4.55"),
            review_count=54,
            event_types="wedding,reception,conference",
        )
        h5.amenities.set([
            amenity_objs["Air Conditioning"],
            amenity_objs["Wi-Fi Internet"],
            amenity_objs["Valet Parking"],
            amenity_objs["Power Backup / Generator"],
        ])

        # Seating arrangements
        for hall_obj in [h1, h2, h3, h4, h5]:
            max_c = hall_obj.capacity_max
            SeatingArrangement.objects.create(hall=hall_obj, name="Banquet Round Tables", capacity=int(max_c * 0.7))
            SeatingArrangement.objects.create(hall=hall_obj, name="Theatre / Auditorium", capacity=int(max_c * 0.95))
            SeatingArrangement.objects.create(hall=hall_obj, name="Floating / Cocktail", capacity=max_c)
            SeatingArrangement.objects.create(hall=hall_obj, name="U-Shape Meeting", capacity=min(int(max_c * 0.25), 80))

        self.stdout.write(self.style.NOTICE("Creating vendors and service packages..."))

        # Vendor 1: Royal Décor & Events
        vp_decor = VendorProfile.objects.create(
            user=vendor_user,
            business_name="Royal Décor & Floral Stylists",
            description="Luxury wedding mandaps, contemporary floral installations, designer stage lighting, and custom bridal backdrops.",
            category="decoration",
            city="Mumbai",
            state="Maharashtra",
            email="vendor@royaldecor.com",
            phone="+91-9855500005",
            is_verified=True,
            rating=Decimal("4.85"),
            review_count=94,
        )

        pkg_decor_1 = ServicePackage.objects.create(
            vendor=vp_decor,
            title="Signature Royal Mandap & Entrance Arch",
            description="Carved pillars, exotic carnations & roses, brass kalash elements, and red carpet runner.",
            price=Decimal("85000.00"),
            pricing_unit="per_event",
            is_active=True,
        )

        ServicePackage.objects.create(
            vendor=vp_decor,
            title="Premium Sangeet & Reception Stage Backdrop",
            description="LED fairy light tunnel, 3D floral arch, couple sofa with side pedestals, and dynamic warm white spot lights.",
            price=Decimal("65000.00"),
            pricing_unit="per_event",
            is_active=True,
        )

        # Vendor 2: ShutterBugs Studio (Photography)
        vp_photo = VendorProfile.objects.create(
            user=vendor_photo,
            business_name="ShutterBugs Cinematic Studio",
            description="High-definition wedding cinematography, candid portraits, drone aerial coverage, and expedited teaser reels.",
            category="photography",
            city="Mumbai",
            state="Maharashtra",
            email="vendor@shutterbugs.com",
            phone="+91-9888800008",
            is_verified=True,
            rating=Decimal("4.90"),
            review_count=138,
        )

        pkg_photo_1 = ServicePackage.objects.create(
            vendor=vp_photo,
            title="Complete Cinematic Wedding Film & Candid Package",
            description="2 Candid Photographers, 2 Cinematographers, Drone aerial shots, 350+ color-graded photographs, and 5-min 4K highlight film.",
            price=Decimal("75000.00"),
            pricing_unit="per_event",
            is_active=True,
        )

        ServicePackage.objects.create(
            vendor=vp_photo,
            title="Traditional Event Photography & Video",
            description="Full-day coverage, live photo printing kiosk, and high-resolution master album.",
            price=Decimal("40000.00"),
            pricing_unit="per_event",
            is_active=True,
        )

        # Vendor 3: Tasty Feasts Gourmet Catering
        vp_cater = VendorProfile.objects.create(
            user=vendor_cater,
            business_name="Tasty Feasts Gourmet Catering",
            description="Exemplary multi-cuisine catering featuring live street-food counters, regional Indian delicacies, and artisan dessert bars.",
            category="catering",
            city="Mumbai",
            state="Maharashtra",
            email="vendor@tastyfeasts.com",
            phone="+91-9899900009",
            is_verified=True,
            rating=Decimal("4.70"),
            review_count=85,
        )

        pkg_cater_1 = ServicePackage.objects.create(
            vendor=vp_cater,
            title="Royal Indian Vegetarian Banquet",
            description="Welcome drinks, 4 hot starters, 2 soups, 6 main courses including Paneer specialties, artisanal breads, and 3 signature sweets.",
            price=Decimal("1100.00"),
            pricing_unit="per_plate",
            is_active=True,
        )

        ServicePackage.objects.create(
            vendor=vp_cater,
            title="Grand Fusion Multi-Cuisine Buffet (Veg + Non-Veg)",
            description="Live chaat counters, dum biryani stations, continental pasta counter, and traditional kulfi display.",
            price=Decimal("1450.00"),
            pricing_unit="per_plate",
            is_active=True,
        )

        # Vendor 4: BeatSound DJ & Lighting
        vp_dj = VendorProfile.objects.create(
            user=vendor_dj,
            business_name="BeatSound Pro Entertainment",
            description="Top Bollywood & Punjabi club DJs, line-array concert sound, truss moving heads, and indoor pyrotechnics.",
            category="dj_sound",
            city="Mumbai",
            state="Maharashtra",
            email="vendor@beatsound.com",
            phone="+91-9810100010",
            is_verified=True,
            rating=Decimal("4.65"),
            review_count=62,
        )

        ServicePackage.objects.create(
            vendor=vp_dj,
            title="Concert Sound & Intelligent Truss Lighting Setup",
            description="4 Top speakers, 2 Subwoofers, 8 Moving Heads, LED Wash pars, wireless mics, and dedicated sound engineer.",
            price=Decimal("45000.00"),
            pricing_unit="per_event",
            is_active=True,
        )

        self.stdout.write(self.style.NOTICE("Creating bookings in various states..."))

        # Booking 1: Approved Wedding Booking for Customer (Ananya Iyer) on Imperial Ballroom
        b1_hall_charge = Decimal("210000.00")  # weekend rate
        b1_cleaning = Decimal("7500.00")
        b1_parking = Decimal("5000.00")
        b1_security = Decimal("50000.00")
        b1_taxable = b1_hall_charge + b1_cleaning
        b1_gst = b1_taxable * Decimal("0.18")
        b1_total = b1_taxable + b1_gst + b1_parking + b1_security

        b1 = Booking.objects.create(
            customer=cust_user,
            hall=h1,
            event_date=datetime.date(2027, 2, 20),
            event_type="wedding",
            slot="full_day",
            guest_count=600,
            hall_charge=b1_hall_charge,
            cleaning_fee=b1_cleaning,
            parking_charge=b1_parking,
            security_deposit=b1_security,
            gst_amount=b1_gst,
            total_amount=b1_total,
            status="approved",
            special_requirements="Requires baarat entry space, mandap setup by 10 AM, and separate bride green room.",
        )

        # Booking 2: Pending Booking for Customer on Pearl Conference Hall
        b2_hall_charge = Decimal("50000.00")
        b2_cleaning = Decimal("3500.00")
        b2_security = Decimal("20000.00")
        b2_taxable = b2_hall_charge + b2_cleaning
        b2_gst = b2_taxable * Decimal("0.18")
        b2_total = b2_taxable + b2_gst + b2_security

        b2 = Booking.objects.create(
            customer=cust_user,
            hall=h3,
            event_date=datetime.date(2026, 12, 15),
            event_type="conference",
            slot="full_day",
            guest_count=120,
            hall_charge=b2_hall_charge,
            cleaning_fee=b2_cleaning,
            security_deposit=b2_security,
            gst_amount=b2_gst,
            total_amount=b2_total,
            status="pending",
            special_requirements="Audio visual team needs access 2 hours prior for testing podium mics.",
        )

        # Booking 3: Completed past booking
        Booking.objects.create(
            customer=cust_user,
            hall=h2,
            event_date=datetime.date(2026, 8, 10),
            event_type="anniversary",
            slot="evening",
            guest_count=200,
            hall_charge=Decimal("120000.00"),
            cleaning_fee=Decimal("6000.00"),
            security_deposit=Decimal("40000.00"),
            gst_amount=Decimal("22680.00"),
            total_amount=Decimal("188680.00"),
            status="completed",
        )

        # Booking 4: Rejected booking with explicit reason
        Booking.objects.create(
            customer=cust_user,
            hall=h4,
            event_date=datetime.date(2026, 11, 28),
            event_type="reception",
            slot="full_day",
            guest_count=450,
            hall_charge=Decimal("140000.00"),
            cleaning_fee=Decimal("5000.00"),
            security_deposit=Decimal("30000.00"),
            gst_amount=Decimal("26100.00"),
            total_amount=Decimal("201100.00"),
            status="rejected",
            rejection_reason="The venue has already been booked for an annual corporate convention on November 28th.",
        )

        self.stdout.write(self.style.NOTICE("Creating vendor enquiries and quotations..."))

        # Enquiry 1: ACCEPTED quotation for Royal Décor
        enq1 = VendorEnquiry.objects.create(
            customer=cust_user,
            vendor=vp_decor,
            package=pkg_decor_1,
            hall=h1,
            event_date=b1.event_date,
            requirements="Royal pink and gold floral theme with rose waterfall mandap and 40 table centerpieces.",
            quoted_price=Decimal("95000.00"),
            quotation_note="Includes upgraded Dutch roses, 40 floral centerpieces, crystal hangings, and dedicated cleanup staff.",
            quoted_at=timezone.now() - datetime.timedelta(days=3),
            status="accepted",
        )

        # Enquiry 2: QUOTED (pending customer acceptance) for ShutterBugs
        enq2 = VendorEnquiry.objects.create(
            customer=cust_user,
            vendor=vp_photo,
            package=pkg_photo_1,
            hall=h1,
            event_date=b1.event_date,
            requirements="Wedding + Reception coverage with traditional album and Instagram reels.",
            quoted_price=Decimal("70000.00"),
            quotation_note="Discounted package rate including 3 teaser reels and drone coverage for evening fireworks.",
            quoted_at=timezone.now() - datetime.timedelta(days=1),
            status="quoted",
        )

        # Enquiry 3: PENDING (awaiting vendor response) for Tasty Feasts
        enq3 = VendorEnquiry.objects.create(
            customer=cust_user,
            vendor=vp_cater,
            package=pkg_cater_1,
            hall=h1,
            event_date=b1.event_date,
            requirements="Vegetarian dinner buffet for 600 attendees with live jalebi and chaat counters.",
            status="pending",
        )

        self.stdout.write(self.style.NOTICE("Creating Cart and Invoice for demonstration..."))

        # Customer Cart with Booking 1 + Accepted Enquiry 1
        cart = Cart.objects.create(customer=cust_user, booking=b1)
        CartItem.objects.create(cart=cart, enquiry=enq1)

        # Demo Invoice for Booking 1 + Accepted Vendor Service
        vendor_total = Decimal("95000.00")
        grand_total = b1.total_amount + vendor_total

        Invoice.objects.create(
            booking=b1,
            invoice_number="INV-2026-0042",
            subtotal=b1_taxable,
            gst_amount=b1_gst,
            vendor_total=vendor_total,
            grand_total=grand_total,
            payment_status="paid",
            payment_date=timezone.now() - datetime.timedelta(days=2),
        )

        self.stdout.write(self.style.SUCCESS("=" * 60))
        self.stdout.write(self.style.SUCCESS("DEMO DATA SEEDING COMPLETE!"))
        self.stdout.write(self.style.SUCCESS("Available Demo Logins:"))
        self.stdout.write("  Platform Admin:  admin@hallbooking.com    / AdminPass123!")
        self.stdout.write("  Tenant Owner:    owner@grandpalace.com    / OwnerPass123!")
        self.stdout.write("  Tenant Manager:  manager@grandpalace.com  / ManagerPass123!")
        self.stdout.write("  Customer:        customer@example.com     / CustomerPass123!")
        self.stdout.write("  Vendor:          vendor@royaldecor.com    / VendorPass123!")
        self.stdout.write(self.style.SUCCESS("=" * 60))

