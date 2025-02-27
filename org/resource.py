from import_export import resources

from hostorg.models import StateProv, Taxclass, Gst
from module.models import Industry

from .models import (
    HistoricalInstSeqId,
    InstSeqId,
    Institution,
    HistoricalDept,
    Dept,
    HistoricalDeptAdm,
    DeptAdm,
    HistoricalMainAdm,
    MainAdm,
    HistoricalStudent,
    Student,
    HistoricalStuModTopicProg,
    StuModTopicProg,
    HistoricalStuModProg,
    StuModProg,
    HistoricalStuModAssess,
    StuModAssess,
    HistoricalStuTopicProg,
    StuTopicProg,
    HistoricalStuTopicAssess,
    StuTopicAssess,
    Order,
    OrderTaxLine,
    StuFileUpload,
    Pricing,
    CourseDuration,
    PassPercent,
    InstModMap,
    StuModMap,
    Dashboard,
    # Payment,
)


from import_export import fields, resources
from import_export.widgets import ForeignKeyWidget, ManyToManyWidget


class HistoricalInstSeqIdResource(resources.ModelResource):
    class Meta:
        model = HistoricalInstSeqId


class InstSeqIdResource(resources.ModelResource):
    class Meta:
        model = InstSeqId


class InstitutionResource(resources.ModelResource):
    domains = fields.Field(
        column_name="domains",
        attribute="domains",
        widget=ManyToManyWidget(Industry, field="title", separator="|"),
    )

    state_prov = fields.Field(
        column_name="state_prov",
        attribute="state_prov",
        widget=ForeignKeyWidget(StateProv, field="title"),
    )

    class Meta:
        model = Institution


class HistoricalDeptResource(resources.ModelResource):
    class Meta:
        model = HistoricalDept


class DeptResource(resources.ModelResource):
    institution = fields.Field(
        column_name="institution",
        attribute="institution",
        widget=ForeignKeyWidget(Institution, field="title"),
    )
    domain = fields.Field(
        column_name="domain",
        attribute="domain",
        widget=ForeignKeyWidget(Industry, field="title"),
    )

    class Meta:
        model = Dept
        fields = (
            "id",
            "title",
            "description",
            "institution",
            "domain",
            "created",
            "modified",
        )


class HistoricalDeptAdmResource(resources.ModelResource):
    class Meta:
        model = HistoricalDeptAdm


class DeptAdmResource(resources.ModelResource):
    dept = fields.Field(
        column_name="dept",
        attribute="dept",
        widget=ForeignKeyWidget(Dept, field="title"),
    )

    class Meta:
        model = DeptAdm


class HistoricalMainAdmResource(resources.ModelResource):
    class Meta:
        model = HistoricalMainAdm


class MainAdmResource(resources.ModelResource):
    institution = fields.Field(
        column_name="institution",
        attribute="institution",
        widget=ForeignKeyWidget(Institution, field="title"),
    )

    class Meta:
        model = MainAdm


class HistoricalStudentResource(resources.ModelResource):
    class Meta:
        model = HistoricalStudent


class StudentResource(resources.ModelResource):
    institution = fields.Field(
        column_name="institution",
        attribute="institution",
        widget=ForeignKeyWidget(Institution, field="title"),
    )
    dept = fields.Field(
        column_name="dept",
        attribute="dept",
        widget=ForeignKeyWidget(Dept, field="title"),
    )

    class Meta:
        model = Student


class HistoricalStuModTopicProgResource(resources.ModelResource):
    class Meta:
        model = HistoricalStuModTopicProg


class StuModTopicProgResource(resources.ModelResource):
    student = fields.Field(
        column_name="student",
        attribute="student",
        widget=ForeignKeyWidget(Student, field="full_name"),
    )

    roll_no = fields.Field()
    institution = fields.Field()
    dept = fields.Field()

    def dehydrate_roll_no(self, obj):
        return obj.student.roll_no

    def dehydrate_institution(self, obj):
        return obj.student.institution.title

    def dehydrate_dept(self, obj):
        return obj.student.dept.title

    class Meta:
        model = StuModTopicProg

    #     def dehydrate_full_title(self, book):
    #         book_name = getattr(book, "name", "unknown")
    #         author_name = getattr(book.author, "name", "unknown")
    #         return '%s by %s' % (book_name, author_name)


class HistoricalStuModProgResource(resources.ModelResource):
    class Meta:
        model = HistoricalStuModProg


class StuModProgResource(resources.ModelResource):
    student = fields.Field(
        column_name="student",
        attribute="student",
        widget=ForeignKeyWidget(Student, field="full_name"),
    )
    roll_no = fields.Field()
    institution = fields.Field()
    dept = fields.Field()

    def dehydrate_roll_no(self, obj):
        return obj.student.roll_no

    def dehydrate_institution(self, obj):
        return obj.student.institution.title

    def dehydrate_dept(self, obj):
        return obj.student.dept.title

    class Meta:
        model = StuModProg


class HistoricalStuModAssessResource(resources.ModelResource):
    class Meta:
        model = HistoricalStuModAssess


class StuModAssessResource(resources.ModelResource):
    student = fields.Field(
        column_name="student",
        attribute="student",
        widget=ForeignKeyWidget(Student, field="full_name"),
    )
    roll_no = fields.Field()
    institution = fields.Field()
    dept = fields.Field()

    def dehydrate_roll_no(self, obj):
        return obj.student.roll_no

    def dehydrate_institution(self, obj):
        return obj.student.institution.title

    def dehydrate_dept(self, obj):
        return obj.student.dept.title

    class Meta:
        model = StuModAssess


class HistoricalStuTopicProgResource(resources.ModelResource):
    class Meta:
        model = HistoricalStuTopicProg


class StuTopicProgResource(resources.ModelResource):
    class Meta:
        model = StuTopicProg


class HistoricalStuTopicAssessResource(resources.ModelResource):
    class Meta:
        model = HistoricalStuTopicAssess


class StuTopicAssessResource(resources.ModelResource):
    student = fields.Field(
        column_name="student",
        attribute="student",
        widget=ForeignKeyWidget(Student, field="full_name"),
    )
    roll_no = fields.Field()
    institution = fields.Field()
    dept = fields.Field()

    def dehydrate_roll_no(self, obj):
        return obj.student.roll_no

    def dehydrate_institution(self, obj):
        return obj.student.institution.title

    def dehydrate_dept(self, obj):
        return obj.student.dept.title

    class Meta:
        model = StuTopicAssess


class OrderResource(resources.ModelResource):
    student = fields.Field(
        column_name="student",
        attribute="student",
        widget=ForeignKeyWidget(Student, field="full_name"),
    )
    blg_state_prov = fields.Field(
        column_name="blg_state_prov",
        attribute="blg_state_prov",
        widget=ForeignKeyWidget(StateProv, field="title"),
    )
    shp_state_prov = fields.Field(
        column_name="shp_state_prov",
        attribute="shp_state_prov",
        widget=ForeignKeyWidget(StateProv, field="title"),
    )
    roll_no = fields.Field()
    institution = fields.Field()
    dept = fields.Field()

    def dehydrate_roll_no(self, obj):
        if not obj.student:
            return ""  
        return obj.student.roll_no

    def dehydrate_institution(self, obj):
        if not obj.student:
            return "" 
        return obj.student.institution.title

    def dehydrate_dept(self, obj):
        if not obj.student:
            return ""  
        return obj.student.dept.title

    class Meta:
        model = Order


class OrderTaxLineResource(resources.ModelResource):
    taxclass = fields.Field(
        column_name="taxclass",
        attribute="taxclass",
        widget=ForeignKeyWidget(Taxclass, field="title"),
    )

    class Meta:
        model = OrderTaxLine


class StuFileUploadResource(resources.ModelResource):
    student = fields.Field(
        column_name="student",
        attribute="student",
        widget=ForeignKeyWidget(Student, field="full_name"),
    )
    roll_no = fields.Field()
    institution = fields.Field()
    dept = fields.Field()

    def dehydrate_roll_no(self, obj):
        return obj.student.roll_no

    def dehydrate_institution(self, obj):
        return obj.student.institution.title

    def dehydrate_dept(self, obj):
        return obj.student.dept.title

    class Meta:
        model = StuFileUpload


class PricingResource(resources.ModelResource):
    institution = fields.Field(
        column_name="institution",
        attribute="institution",
        widget=ForeignKeyWidget(Institution, field="title"),
    )
    dept = fields.Field(
        column_name="dept",
        attribute="dept",
        widget=ForeignKeyWidget(Dept, field="title"),
    )
    gst = fields.Field(
        column_name="gst",
        attribute="gst",
        widget=ForeignKeyWidget(Gst, field="title"),
    )

    inter_st_taxes = fields.Field(
        column_name="inter_st_taxes",
        attribute="inter_st_taxes",
        widget=ManyToManyWidget(Taxclass, field="title", separator="|"),
    )

    intra_st_taxes = fields.Field(
        column_name="intra_st_taxes",
        attribute="intra_st_taxes",
        widget=ManyToManyWidget(Taxclass, field="title", separator="|"),
    )

    class Meta:
        model = Pricing


class CourseDurationResource(resources.ModelResource):
    institution = fields.Field(
        column_name="institution",
        attribute="institution",
        widget=ForeignKeyWidget(Institution, field="title"),
    )

    class Meta:
        model = CourseDuration


class PassPercentResource(resources.ModelResource):
    institution = fields.Field(
        column_name="institution",
        attribute="institution",
        widget=ForeignKeyWidget(Institution, field="title"),
    )

    class Meta:
        model = PassPercent


class InstModMapResource(resources.ModelResource):
    institution = fields.Field(
        column_name="institution",
        attribute="institution",
        widget=ForeignKeyWidget(Institution, field="title"),
    )

    class Meta:
        model = InstModMap


# class PaymentResource(resources.ModelResource):
#     institution = fields.Field(
#         column_name="institution",
#         attribute="institution",
#         widget=ForeignKeyWidget(Institution, field="title"),
#     )

#     class Meta:
#         model = Payment


class StuModMapResource(resources.ModelResource):
    student = fields.Field(
        column_name="student",
        attribute="student",
        widget=ForeignKeyWidget(Student, field="full_name"),
    )
    roll_no = fields.Field()
    institution = fields.Field()
    dept = fields.Field()

    def dehydrate_roll_no(self, obj):
        return obj.student.roll_no

    def dehydrate_institution(self, obj):
        return obj.student.institution.title

    def dehydrate_dept(self, obj):
        return obj.student.dept.title

    class Meta:
        model = StuModMap
