from django.contrib.auth.decorators import login_required
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BlogForm
from .models import Blog


def blog_list(request):
    return render(request, "blog/blog_list.html", {"blogs": Blog.objects.all()})


def blog_detail(request, pk):
    blog = get_object_or_404(Blog, pk=pk)
    Blog.objects.filter(pk=blog.pk).update(likes=F("likes") + 1)
    blog.refresh_from_db(fields=["likes"])
    return render(request, "blog/blog_detail.html", {"blog": blog})


@login_required
def blog_create(request):
    form = BlogForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("blog:list")
    return render(request, "blog/blog_form.html", {"form": form})


@login_required
def blog_update(request, pk):
    blog = get_object_or_404(Blog, pk=pk)
    form = BlogForm(request.POST or None, instance=blog)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("blog:detail", pk=blog.pk)
    return render(request, "blog/blog_form.html", {"form": form, "blog": blog})


@login_required
def blog_delete(request, pk):
    blog = get_object_or_404(Blog, pk=pk)
    if request.method == "POST":
        blog.delete()
        return redirect("blog:list")
    return render(request, "blog/blog_confirm_delete.html", {"blog": blog})
