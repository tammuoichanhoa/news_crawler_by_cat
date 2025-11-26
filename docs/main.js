$(function () {
    $('.icon-facebook').click(function (event) {
        var url = window.location.href;

        window.open('https://www.facebook.com/sharer/sharer.php?u=' + url,
            'facebook-share-dialog',
            'width=600,height=400'
        );
    });

    $('.icon-copy').click(function (event) {
        navigator.clipboard.writeText(window.location.href);

        $('.icon-copy').addClass('copied');
    });

    $('.icon-print').click(function (event) {
        var divToPrint = document.getElementById('news-detail');

        var newWin = window.open('', 'Print-Window');

        newWin.document.open();

        newWin.document.write('<html><body onload="window.print()">' + divToPrint.innerHTML + '</body></html>');

        newWin.document.close();

        setTimeout(function () { newWin.close(); }, 10);

        //$('#news-detail').printThis();
    });
});

$(document).ready(function () {
    "use strict";

    //menu
    $('.menu-item').click(function () {
        var $this = $(this);

        sessionStorage.setItem("bbg-menu-vi", $this.text());

        $('.menu-item').each(function () {
            var $item = $(this);

            if ($item.text() == $this.text()) {
                $item.addClass('active');
            }
            else {
                $item.removeClass('active');
            }
        });
    });

    // Show menu mobie
    $('.js-toggle-menu').on('click', function (e) {
        $('.js-menu-overlay').addClass('active');
        $('.menu-mobile').addClass('active');
        $('.main-menu-mobile').addClass('show');

        $('.menu-mobile .main-menu__link > ul li a:not(".sub-menu")').on('click', function (e) {
            $('.main-menu-mobile').removeClass('show');
            $('.menu-mobile').removeClass('active');
            $('.js-menu-overlay').removeClass('active');
        });
    });

    $('.js-menu-overlay').on('click', function(e){
        $('.menu-mobile').removeClass('active');
        $('.js-menu-overlay').removeClass('active');
    })
    $('.js-close-menu').on('click', function(e){
        $('.menu-mobile').removeClass('active');
        $('.js-menu-overlay').removeClass('active');
    })

    // comment dropdown
    $('.js-toggle-comment').on('click', function(e){
        $('.js-form-comment').toggleClass('active');

        const auth = sessionStorage.getItem("bbg-google-auth");

        if (auth != undefined && auth.length > 0) {
            const responsePayload = jwt_decode(auth);

            console.log("ID: " + responsePayload.sub);
            console.log('Full Name: ' + responsePayload.name);
            console.log('Given Name: ' + responsePayload.given_name);
            console.log('Family Name: ' + responsePayload.family_name);
            console.log("Image URL: " + responsePayload.picture);
            console.log("Email: " + responsePayload.email);

            $('.js-form-comment #comment-name').val(responsePayload.name);
            $('.js-form-comment #comment-email').val(responsePayload.email);
        }
        else {
            document.querySelector('.g_id_signin div[role=button]').click();
        }
    })
 
    // Toggle submenu mobile
    $(document).on('click', 'li .sub-menu', function (e) {
        var $this = $(this);
        var $thisParent = $this.closest('li');
        if ($thisParent.length) {
            $thisParent.toggleClass('show-submenu').find('> .sub').stop().slideToggle();
        }
        e.preventDefault();
        return false;
    });

    $('#search').keypress(function (e) {
        var str = $('#search').val();
        var url = "/tim-kiem?s=" + str + "&u=" + Math.floor(Date.now() / 1000);
        if (e.keyCode == 13) {
            location.href = url;
        }
    });

    $('#search-btn').click(function () {
        var str = $('#search').val();

        if (str && str !== "") {
            location.href = "/tim-kiem?s=" + str + "&u=" + Math.floor(Date.now() / 1000);
        }
    });

    $('#search-mobile').keypress(function (e) {
        var str = $('#search-mobile').val();
        var url = "/tim-kiem?s=" + str + "&u=" + Math.floor(Date.now() / 1000);
        if (e.keyCode == 13) {
            location.href = url;
        }
    });

    $('#search-btn-mobile').click(function () {
        var str = $('#search-mobile').val();

        if (str && str !== "") {
            location.href = "/tim-kiem?s=" + str + "&u=" + Math.floor(Date.now() / 1000);
        }
    });

    $('.news-detail__head .setFont span').click(function (event) {
        var $this = $(this);
        var size = 20;

        if (event.target.id == 'fontSmall') {
            size = 16;
        }
        else if (event.target.id == 'fontBig') {
            size = 24;
        }

        $('.news-detail__head .setFont span').removeClass('active');

        $this.addClass('active');

        $('.news-detail__thumbnail p').css({ 'fontSize': size });
        $('.news-details__content p').css({ 'fontSize': size });
    });

    $('#btn-toggle-comment').click(function () {
        if ($('.form-comment-open').length) {
            $('.form-comment').removeClass('d-block');
            $('.form-comment').addClass('d-none');

            $('.form-comment').removeClass('form-comment-open');
        }
        else {
            $('.form-comment').removeClass('d-none');
            $('.form-comment').addClass('d-block');

            $('.form-comment').addClass('form-comment-open');
        }
    });

    $('#comment-submit').click(function () {
        let name = document.getElementById("comment-name").value
        let email = document.getElementById("comment-email").value
        let tel = document.getElementById("comment-tel").value
        let comment = document.getElementById("comment-content").value

        if (name == '' || email == '' || tel == '' || comment == '') return;

        let url = $('#comment-code').html();

        var data = {};

        data["FullName"] = name;
        data["Email"] = email;
        data["PhoneNumber"] = tel;
        data["CONTENT"] = comment;
        data["Url"] = url;
        data["domain"] = "baobacgiang.vn";

        postData('https://api.baobacgiang.vn/' + 'api/content/comment-post', data, 'POST')
            .then((data) => {
                console.log(data); // JSON data parsed by `data.json()` call

                //$('#comment-count').html(data);

                alert("Gửi phản hồi bài viết thành công, đợi xử lý");
            });
    });

    $('.scroll-top').click(function () {
        window.scrollTo(1, 1);
    });
});

window.onload = function (e) {
    //window.scrollBy(1, 1);

    if ($('#category-code').html() != '') {
        sessionStorage.setItem("bbg-menu-vi", $('#category-code').html());
    }

    var menu = sessionStorage.getItem("bbg-menu-vi");

    if (!menu || menu === "undefined") {
        menu = '';
    }

    //console.log('menu => ' + menu);

    $('.menu-item').each(function () {
        var $item = $(this);

        //console.log($item.text());

        if ($item.text() == menu) {
            $item.addClass('active');
        }
        else {
            $item.removeClass('active');
        }
    });

    if ($(window).width() < 768 && $('.icon-social-top').length > 0) {
        if ($('.header-mobile-right .icon-social-top') == null || $('.header-mobile-right .icon-social-top').length == 0) {
            $('.icon-social-top').appendTo('.header-mobile-right');
            $('.header-mobile-right .header-share').removeClass('show-flex');
        }
    } else {
        if ($('.news-detail__head-social .icon-social-top') == null || $('.news-detail__head-social .icon-social-top').length == 0) {
            $('.icon-social-top').appendTo('.news-detail__head-social');
            $('.header-mobile-right .header-share').addClass('show-flex');
			//console.log($('.header-mobile-right .header-share'));
        }
    }

    ZaloSocialSDK.reload();

    //if ($('#comment-code').html() != '') {
    //    postData('https://api.baobacgiang.com.vn/' + 'api/content/comment-total-count?domain=cn.baobacgiang.com.vn' + '&url=' + $('#comment-code').html(), null, 'GET')
    //        .then((data) => {
    //            //console.log(data); // JSON data parsed by `data.json()` call

    //            $('#comment-count').html(data);
    //        });
    //}

    new Cuttr('.font-tin-loai1-sapo', {
        truncate: 'words',
        length: 40,
        ending: '... <span class="ssm">.</span>'
    });

    new Cuttr('.font-tin-noi-bat-sapo', {
        truncate: 'words',
        length: 40,
        ending: '... <span class="ssm">.</span>'
    });

    new Cuttr('.font-tin-loai2-sapo', {
        truncate: 'words',
        length: 40,
        ending: '... <span class="ssm">.</span>'
    });

    new Cuttr('.font-tin-loai3-sapo', {
        truncate: 'words',
        length: 40,
        ending: '... <span class="ssm">.</span>'
    });

    new Cuttr('.font-tin-loai4-sapo', {
        truncate: 'words',
        length: 40,
        ending: '... <span class="ssm">.</span>'
    });

    new Cuttr('.font-tin-the-thao-sapo', {
        truncate: 'words',
        length: 40,
        ending: '... <span class="ssm">.</span>'
    });
    new Cuttr('.font-tin-loai5-sapo', {
        truncate: 'words',
        length: 35,
        ending: '... <span class="ssm">.</span>'
    });
    new Cuttr('.lanh-dao-sapo', {
        truncate: 'words',
        length: 40,
        ending: '... <span class="ssm">.</span>'
    });
    new Cuttr('.lanh-dao-sapo p', {
        truncate: 'words',
        length: 40,
        ending: '... <span class="ssm">.</span>'
    });

    new Cuttr('.LeadSubStringTinlienquan', {
        truncate: 'words',
        length: 38,
        ending: '... <span class="ssm">.</span>'
    });

    new Cuttr('._item_sapo p', {
        truncate: 'words',
        length: 38,
        ending: '... <span class="ssm">.</span>'
    });
}

$(function () {
    var pathName = document.location.pathname;
    window.onbeforeunload = function () {
        var scrollPosition = $(document).scrollTop();
        sessionStorage.setItem("scrollPosition_" + pathName, scrollPosition.toString());
    }
    if (sessionStorage["scrollPosition_" + pathName]) {
        $(document).scrollTop(sessionStorage.getItem("scrollPosition_" + pathName));
    }
});

$(document).ready(function () {
    var lastScrollTop = 0;

    $(window).scroll(function () {
        var st = $(this).scrollTop();
        var isUp = true;
        if (st >= lastScrollTop) {
            isUp = false; // downscroll code
        } else {
            isUp = true; // upscroll code
        }
        lastScrollTop = st;

        if ($('.long-form').length) {
            $('header').css('position', 'fixed');
            $('header').css('z-index', 999);
            $('header').css('top', 0);
            $('header').css('margin', '0 auto');
            $('header').css('left', 0);
            $('header').css('right', 0);

            $('.taskbar__category h2').text($('#category-code').html());
            $('.is-sitename').text($('#category-code').html());

            $('#sound').css('display', 'none');
            $('#speech').css('display', 'none');

            return;
        }

        if ($('.is-wrapper').length) {
            $('header').css('position', 'fixed');
            $('header').css('z-index', 999);
            $('header').css('top', 0);
            $('header').css('margin', '0 auto');
            $('header').css('left', 0);
            $('header').css('right', 0);

            $('.taskbar__category h2').text($('#category-code').html());
            $('.is-sitename').text($('#category-code').html());

            $('.is-sitename').text($('#category-code').html());
            $(".is-logo-link").attr("href", "/" + $('#category-code').html())


            $('#sound').css('display', 'none');
            $('#speech').css('display', 'none');

            return;
        }

        $('#sound').css('display', 'block');
        $('#speech').css('display', 'block');

        if ($(this).scrollTop() > 100) {
            //$('.main-menu').css('position', 'fixed');
            //$('.main-menu').css('z-index', 999);
            //$('.main-menu').css('top', 0);
            ////$('.main-menu').css('margin', '0 auto');
            //$('.main-menu').css('left', 0);
            //$('.main-menu').css('right', 0);
            //$('.main-menu').css('margin-top', '30px');

            $('.main-menu').addClass('menu-sticky');

            $('#sound').css('bottom', 60);
            $('#speech').css('bottom', 20);

            $('.ads').css('position', 'fixed');
            $('.ads').css('z-index', -1);
            $('.ads').css('top', 43);
            $('.ads').css('width', 283);
            $('.ads').css('height', 943);
        }
        else {
            //$('.main-menu').css('position', 'relative');
            //$('.main-menu').css('z-index', '');
            //$('.main-menu').css('top', '');
            //$('.main-menu').css('margin', '');
            //$('.main-menu').css('left', '');
            //$('.main-menu').css('right', '');

            $('.main-menu').removeClass('menu-sticky');

            $('#sound').css('bottom', 60);
            $('#speech').css('bottom', 20);

            $('.ads').css('position', 'relative');
            $('.ads').css('z-index', '');
            $('.ads').css('top', '');
            $('.ads').css('width', '');
            $('.ads').css('height', '');
        }
    });

    $(window).resize(function () {
        //if ($(window).width() < 768 && $('.icon-social-top').length > 0) {
        //    $('.icon-social-top').appendTo('.header-mobile-right');
        //    $('.header-share').hide()
        //} else {
        //    $('.icon-social-top').appendTo('.news-detail__head-social');
        //    $('.header-share').show()
        //}

        if ($(window).width() < 768 && $('.icon-social-top').length > 0) {
            if ($('.header-mobile-right .icon-social-top') == null || $('.header-mobile-right .icon-social-top').length == 0) {
                $('.icon-social-top').appendTo('.header-mobile-right');
                $('.header-mobile-right .header-share').removeClass('show-flex');
            }
        } else {
            if ($('.news-detail__head-social .icon-social-top') == null || $('.news-detail__head-social .icon-social-top').length == 0) {
                $('.icon-social-top').appendTo('.news-detail__head-social');
                $('.header-mobile-right .header-share').addClass('show-flex');
            }
        }
    });
});

$(window).scroll(function () {

    // selectors
    var $window = $(window),
        $body = $('body'),
        $panel = $('.section');

    // Change 33% earlier than scroll position so colour is there when you arrive.
    var scroll = $window.scrollTop() + ($window.height() / 3);

    $('.section').removeClass('active');

    $panel.each(function () {
        var $this = $(this);

        // if position is within range of this panel.
        // So position of (position of top of div <= scroll position) && (position of bottom of div > scroll position).
        // Remember we set the scroll to 33% earlier in scroll var.
        if ($this.position().top <= scroll && $this.position().top + $this.height() > scroll) {
            $this.addClass('active');

        }
    });

}).scroll();

var $isplay = false;
var $speechLink;
var $speechGender;

function getSelectionText() {
    var text = "";
    if (window.getSelection) {
        text = window.getSelection().toString();
        // for Internet Explorer 8 and below. For Blogger, you should use &amp;&amp; instead of &&.
    } else if (document.selection && document.selection.type != "Control") {
        text = document.selection.createRange().text;
    }
    return text;
}

$(document).ready(function () { // when the document has completed loading
    if (localStorage["vi.baobacgiang.com.vn_" + "sound"]) {
        $speechLink = localStorage["vi.baobacgiang.com.vn_" + "sound"] == "true" ? true : false;
    }
    else {
        $speechLink = false;
    }

    if ($speechLink) {
        $('#sound > i').removeClass('fa-volume-mute');
        $('#sound > i').addClass('fa-volume-up');
    }
    else {
        $('#sound > i').removeClass('fa-volume-up');
        $('#sound > i').addClass('fa-volume-mute');
    }

    if (localStorage["cn.baobacgiang.com.vn_" + "speech"]) {
        $speechGender = localStorage["cn.baobacgiang.com.vn_" + "speech"];
    }
    else {
        $speechGender = 'Female';
    }

    if ($speechGender == 'Female') {
        $('#speech > i').removeClass('fa-user-nurse');
        $('#speech > i').addClass('fa-user-tie');
    }
    else {
        $('#speech > i').removeClass('fa-user-tie');
        $('#speech > i').addClass('fa-user-nurse');
    }

    $(document).mouseup(function (e) { // attach the mouseup event for all div and pre tags
        if (!$speechLink) return;

        $isplay = true;

        setTimeout(function () { // When clicking on a highlighted area, the value stays highlighted until after the mouseup event, and would therefore stil be captured by getSelection. This micro-timeout solves the issue. 
            if ($isplay) {
                responsiveVoice.cancel(); // stop anything currently being spoken
                responsiveVoice.speak(getSelectionText(), "Chinese " + $speechGender); //speak the text as returned by getSelectionText

                $isplay = false;
            }
        }, 1);
    });

    $('#sound').click(function () {
        $speechLink = !$speechLink;

        if ($speechLink) {
            $('#sound > i').removeClass('fa-volume-mute');
            $('#sound > i').addClass('fa-volume-up');
        }
        else {
            $('#sound > i').removeClass('fa-volume-up');
            $('#sound > i').addClass('fa-volume-mute');
        }

        localStorage.setItem("vi.baobacgiang.com.vn_" + "sound", $speechLink);
    });

    $('#speech').click(function () {

        if ($speechGender == 'Female') {
            $speechGender = 'Male';
            $('#speech > i').removeClass('fa-user-nurse');
            $('#speech > i').addClass('fa-user-tie');
        }
        else {
            $speechGender = 'Female';
            $('#speech > i').removeClass('fa-user-tie');
            $('#speech > i').addClass('fa-user-nurse');
        }
        localStorage.setItem("vi.baobacgiang.com.vn_" + "speech", $speechGender);
    });

    $('a').mouseenter(function () {

        if (!$speechLink) return;

        responsiveVoice.cancel(); // Cancel anything else that may currently be speaking
        responsiveVoice.speak($(this).text(), "Chinese " + $speechGender); // Speak the text contents of all nodes within the current 'a' tag
    });

    // Show menu mobie
    $('.js-toggle-menu').on('click', function (e) {
        console.log('js-toggle-menu');

        $('.js-menu-overlay').addClass('active');
        $('.menu-mobile').addClass('active');

        $('.menu-mobile .main-menu__link > ul li a:not(".sub-menu")').on('click', function (e) {
            $('.menu-mobile').removeClass('active');
            $('.js-menu-overlay').removeClass('active');
        });
    });
});

async function postData(url = '', data = {}, method) {
    // Default options are marked with *
    //console.log(data);
    //console.log(JSON.stringify(data));
    const response = await fetch(url, {
        method: method, // *GET, POST, PUT, DELETE, etc.
        mode: 'cors', // no-cors, *cors, same-origin
        cache: 'no-cache', // *default, no-cache, reload, force-cache, only-if-cached
        credentials: 'same-origin', // include, *same-origin, omit
        headers: {
            'Content-Type': 'application/json'
            // 'Content-Type': 'application/x-www-form-urlencoded',
        },
        redirect: 'follow', // manual, *follow, error
        referrerPolicy: 'no-referrer', // no-referrer, *no-referrer-when-downgrade, origin, origin-when-cross-origin, same-origin, strict-origin, strict-origin-when-cross-origin, unsafe-url
        body: data == null ? null : JSON.stringify(data) // body data type must match "Content-Type" header
    });
    //console.log(response);

    return response;
}


$(document).ready(function () {

    // Get height of original column you want to match
    var boxheight = $('.cuocthi-noibat').outerHeight();

    //console.log(boxheight);

    // Output same height on particular element or element(s)
    $('.cuocthi-thele').outerHeight(boxheight);

    //cloneChuyenTrang();
    if ($.fancybox != null) {
        Fancybox.bind("[data-fancybox]", {
        });
    }

    var load_more_button = document.querySelector(".news-relates-paginate-btn");

    if (!(load_more_button == '' || load_more_button == undefined)) {
        load_more_button.addEventListener('click', load_more_related);
    }
});


function cloneChuyenTrang() {
    if ($('.chuyen-trang-menu .chuyen-trang-list') != null) {
        $('.chuyen-trang-menu .chuyen-trang-list').remove();
    }

    let $el = $('.chuyen-trang-list').clone();
    $('.chuyen-trang-menu').append($el);
}

function goHomePage(url) {
    sessionStorage.setItem("scrollPosition_" + url, "1".toString());
    location.href = url;
}


$(document).ready(function () {
    $('.slide-photo .owl-carousel').owlCarousel({
        loop: true,
        nav: true,
        margin: 10,
        navText: [
            '<i class="fa fa-angle-left" aria-hidden="true"></i>',
            '<i class="fa fa-angle-right" aria-hidden="true"></i>'
        ],
        responsive: {
            0: {
                items: 1
            },
            600: {
                items: 2
            },
            960: {
                items: 2
            },
            1200: {
                items: 2
            }
        }
    });
    var owl = $('.slide-photo .owl-carousel');
    owl.on('mousewheel', '.owl-stage', function (e) {
        var curr = $(this);
        if (e.deltaY > 0) {
            curr.trigger('prev.owl');
        } else {
            curr.trigger('next.owl');
        }
        e.preventDefault();
    });
});

function vote_commit() {
    var pathName = document.location.pathname.split('?')[0];
    var fingerprint = sessionStorage.getItem('fingerprint');

    var paths = pathName.split('/');

    if (paths.constructor === Array && paths.length > 0) {
        var url = paths[paths.length - 1];

        //console.log($(this));

        var value = $(this).data('vote');

        //console.log(value);

        postData('api/data/vote/' + url + '?ip=' + fingerprint + '&v=' + value, null, 'POST')
            .then((response) => {
                if (response.status >= 200 && response.status < 300) {
                    return response.json().then((data) => {

                        vote();
                    }).catch((err) => {
                        console.log(err);
                    })
                }
            });
    }
}

function vote() {
    var pathName = document.location.pathname.split('?')[0];
    var fingerprint = sessionStorage.getItem('fingerprint');

    var paths = pathName.split('/');

    if (paths.constructor === Array && paths.length > 0)
    {
        var url = paths[paths.length - 1];

        postData('api/data/vote/' + url + '?ip=' + fingerprint, null, 'GET')
            .then((response) => {
                if (response.status >= 200 && response.status < 300) {
                    return response.json().then((data) => {
                        //console.log(data);

                        var container = document.querySelector(".news-detail-vote-action");
                        container.innerHTML = '';

                        var divContainer = document.createElement('div');
                        divContainer.className = 'd-flex flex-row align-items-center news-detail-vote-action-detail';
                        container.appendChild(divContainer);

                        if (data.vote === 0) {
                            var button4 = document.createElement("span");
                            button4.innerHTML = 'Bình chọn:';
                            button4.className = 'news-detail-vote-action-total-label';
                            divContainer.appendChild(button4);

                            for (var i = 1; i <= 2; i++) {
                                var button = document.createElement("button");
                                button.setAttribute("data-vote", i); 
                                button.innerHTML = '<span class="news-detail-vote news-detail-vote-action-' + i + '"></span>';
                                button.className = 'btn';
                                button.addEventListener('click', vote_commit);
                                divContainer.appendChild(button);
                            }
                        }
                        else {
                            var button4 = document.createElement("button");
                            button4.innerHTML = '<span class="news-detail-vote-action-total-label">Bình chọn của bạn: </span><span class="news-detail-vote news-detail-vote-' + data.vote + '"></span>';
                            button4.className = 'btn';
                            divContainer.appendChild(button4);
                        }

                        var button3 = document.createElement("div");
                        button3.innerHTML = '<span class="news-detail-vote-action-total-label">Số người bình chọn: </span><span class="news-detail-vote-action-total">' + data.total + '</span>';
                        button3.className = 'btn d-flex flex-row';
                        container.appendChild(button3);

                        return data;
                    }).catch((err) => {
                        console.log(err);
                    }) 
                }
            });
    }
}

function load_more_related() {
    //console.log($(this));

    let pageNumber = parseInt($(this).data('page')) + 1;
    let pageSize = parseInt($(this).data('size'));
    let skipId = $(this).data('skip-id');
    let url = $('#category-code').html();
    let sub_path = $(this).data('path');

    if (sub_path == undefined) sub_path = "";

    var container = document.querySelector(".news-relates-row");
    var load_more_button = document.querySelector(".news-relates-paginate-btn");

    $(this).data('page', pageNumber);

    var query = 'api/data/' + url + '/' + sub_path + '?pageSize=' + pageSize + '&pageNumber=' + pageNumber;

    if (sub_path === "find") {
        let search_content = $(this).data('search');

        query = 'api/data/' + sub_path + '?pageSize=' + pageSize + '&pageNumber=' + pageNumber + '&param=' + search_content;
    }

    if (skipId != undefined && skipId != "")
    {
        query += '&skipId=' + skipId;
    }

    console.log(query);

    postData(query, null, 'GET')
        .then((response) => {
            if (response.status >= 200 && response.status < 300) {
                return response.text().then((html) => {
                    console.log('response => ' + html.length);

                    if (html.length == 0 || html == "") {
                        load_more_button.remove();
                    }
                    else {
                        var divContainer = document.createElement('div');
                        divContainer.innerHTML = html;
                        divContainer.className = 'row';
                        container.appendChild(divContainer);
                    }
                }).catch((err) => {
                    console.log(err);

                    load_more_button.remove();
                })
            }
        });
}
