from django.db import models
from django_extensions.db.models import (
    TimeStampedModel,
    TitleDescriptionModel,
    TitleSlugDescriptionModel,
)
from simple_history.models import HistoricalRecords

from hostorg.models import HostAdm
from org.models import Institution, Dept, Student, MainAdm, DeptAdm
from django.db import transaction
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
    user_passes_test,
)

from django.conf import settings

from django_fsm import FSMField, transition


class TicketStatus(object):
    """
    Constants to represent the `state`s of the PublishableModel
    """

    NEW = "new"  # Early stages of content editing
    ASSIGNED = "assigned"  # Ready to be published
    REASSIGNED = "reassigned"  # Visible on the website
    WIP = "wip"  # Period for which the model is set to display has passed
    CLOSED = "closed"  # Soft delete state
    FIXED = "fixed"  # Soft delete state
    CANCELLED = "cancelled"  # Soft delete state

    CHOICES = (
        (NEW, NEW),
        (ASSIGNED, ASSIGNED),
        (REASSIGNED, REASSIGNED),
        (WIP, WIP),
        (CLOSED, CLOSED),
        (FIXED, FIXED),
        (CANCELLED, CANCELLED),
    )


class TicketCat(TitleDescriptionModel, TimeStampedModel):
    class Meta:
        verbose_name = "Ticket Category"
        verbose_name_plural = "Ticket Categories"

    def __str__(self):
        return self.title


class Ticket(TimeStampedModel):
    institution = models.ForeignKey(
        Institution, related_name="+", on_delete=models.CASCADE, blank=True, null=True
    )
    dept = models.ForeignKey(
        Dept, related_name="+", on_delete=models.PROTECT, blank=True, null=True
    )
    student = models.ForeignKey(
        Student, related_name="+", on_delete=models.PROTECT, blank=True, null=True
    )
    inst_adm = models.ForeignKey(
        MainAdm,
        verbose_name="Institution Admin",
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    dept_adm = models.ForeignKey(
        DeptAdm,
        verbose_name="Dept Admin",
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )

    cat = models.ForeignKey(
        TicketCat,
        verbose_name="Category",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )

    issue_summ = models.CharField(max_length=100, verbose_name="Issue Summary")
    issue_desc = models.CharField(
        max_length=255, verbose_name="Issue Description", blank=True, null=True
    )

    issue_dt = models.DateField(verbose_name="Issue Date")

    assigned_to = models.ForeignKey(
        HostAdm,
        verbose_name="Assigned To",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )

    # status = models.CharField(
    #     choices=[
    #         ("new", "New"),
    #         ("assigned", "assigned"),
    #         ("reassigned", "reassigned"),
    #         ("wip", "work in progress"),
    #         ("closed", "closed"),
    #     ],
    #     max_length=50,
    #     blank=True,
    #     null=True,
    # )

    status = FSMField(
        default=TicketStatus.NEW, choices=TicketStatus.CHOICES, protected=True
    )
    logged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )

    history = HistoricalRecords()

    @transition(
        field=status,
        source=[TicketStatus.NEW],
        target=TicketStatus.ASSIGNED,
    )
    def assign_ticket(self):
        pass

    @transition(
        field=status,
        source=[TicketStatus.WIP],
        target=TicketStatus.FIXED,
    )
    def fixed_ticket(self):
        pass

    @transition(
        field=status,
        source=[TicketStatus.FIXED],
        target=TicketStatus.CLOSED,
    )
    def close_ticket(self):
        pass

    @transition(
        field=status,
        source=[
            TicketStatus.NEW,
            TicketStatus.ASSIGNED,
            TicketStatus.REASSIGNED,
            TicketStatus.WIP,
        ],
        target=TicketStatus.CANCELLED,
    )
    def cancel_ticket(self):
        pass

    @transition(
        field=status,
        source=[
            TicketStatus.ASSIGNED,
            TicketStatus.REASSIGNED,
            TicketStatus.WIP,
        ],
        target=TicketStatus.REASSIGNED,
    )
    def reassign_ticket(self):
        pass

    @transition(
        field=status,
        source=[
            TicketStatus.ASSIGNED,
            TicketStatus.REASSIGNED,
        ],
        target=TicketStatus.WIP,
    )
    def process_ticket(self):
        pass

    @transaction.atomic
    def new(self, user):
        # create auth user
        self.logged_by = user
        # self.status = "new"
        self.save()

    # obsolete

    @transaction.atomic
    def assign(self, assigned_to, user, comment):
        # create auth user
        self.assigned_to = assigned_to
        self.updated_by = user
        self.status = "assigned"
        self.save()
        # update ticket comment
        TicketComment.objects.create(
            ticket=self,
            comment=comment,
            updated_by=user,
        )

    # @transaction.atomic
    # def reassign(self, host_adm, user, comment):
    #     # create auth user
    #     self.host_adm = host_adm
    #     self.updated_by = user
    #     self.status = "reassigned"
    #     self.save()
    #     # update ticket comment
    #     TicketComment.objects.create(
    #         ticket=self,
    #         comment=comment,
    #         updated_by=user,
    #     )
    # obsolete

    @transaction.atomic
    def close(self, user, comment):
        # create auth user
        self.updated_by = user
        self.status = "closed"
        self.save()
        # update ticket comment
        TicketComment.objects.create(
            ticket=self,
            comment=comment,
            updated_by=user,
        )

    @transaction.atomic
    def update(self, **kwargs):
        # update ticket
        for k, v in kwargs.items():
            if k in [
                "institution",
                "dept",
                "student",
                "inst_adm",
                "dept_adm",
                "cat",
                "issue_summ",
                "issue_desc",
                "issue_dt",
                "assigned_to",
                # "status",
            ]:
                setattr(self, k, v)

        st = kwargs.get("status")
        if st == "assigned":
            self.assign_ticket()
        elif st == "reassigned":
            self.reassign_ticket()
        elif st == "closed":
            self.close_ticket()
        elif st == "cancelled":
            self.cancel_ticket()
        elif st == "wip":
            self.process_ticket()
        elif st == "fixed":
            self.fixed_ticket()

        else:
            raise Exception("Invalid status transition.")

        self.logged_by = kwargs.get("user")
        self.save()

        # update ticket comment
        TicketComment.objects.create(
            ticket=self,
            comment=kwargs.get("comment"),
            updated_by=kwargs.get("user"),
        )

    # obsolete
    @transaction.atomic
    def delete_adm(self):
        TicketComment.objects.filter(ticket=self).delete()
        self.delete()

    class Meta:
        verbose_name = "Ticket"
        verbose_name_plural = "Tickets"

    def __str__(self):
        return self.issue_summ


# business rule: force one of either hostadm, student, inst_adm, dept_adm to be present when putting a comment


class TicketComment(TimeStampedModel):
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE)

    comment = models.CharField(max_length=255)

    # all of these fields need to be figured out based on logged in user
    host_adm = models.ForeignKey(
        HostAdm,
        verbose_name="Host Admin/ Employee",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    student = models.ForeignKey(
        Student, related_name="+", on_delete=models.PROTECT, blank=True, null=True
    )
    inst_adm = models.ForeignKey(
        MainAdm,
        verbose_name="Institution Admin",
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    dept_adm = models.ForeignKey(
        DeptAdm,
        verbose_name="Dept Admin",
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )

    # this is the currently logged in user

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, blank=True, null=True
    )

    class Meta:
        verbose_name = "Ticket Comment"
        verbose_name_plural = "Ticket Comments"
