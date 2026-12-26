{
	"patcher": {
		"fileversion": 1,
		"appversion": {
			"major": 7,
			"minor": 0,
			"revision": 6,
			"architecture": "x64",
			"modernui": 1
		},
		"rect": [
			278.0,
			319.0,
			202.0,
			17.0
		],
		"bgcolor": [
			0.094118,
			0.094118,
			0.094118,
			1.0
		],
		"editing_bgcolor": [
			0.094118,
			0.094118,
			0.094118,
			1.0
		],
		"bglocked": 0,
		"openinpresentation": 1,
		"default_fontsize": 10.0,
		"default_fontface": 0,
		"default_fontname": "Arial Bold",
		"gridonopen": 1,
		"gridsize": [
			15.0,
			15.0
		],
		"gridsnaponopen": 1,
		"objectsnaponopen": 1,
		"statusbarvisible": 2,
		"toolbarvisible": 1,
		"lefttoolbarpinned": 0,
		"toptoolbarpinned": 0,
		"righttoolbarpinned": 0,
		"bottomtoolbarpinned": 0,
		"toolbars_unpinned_last_save": 0,
		"tallnewobj": 0,
		"boxanimatetime": 200,
		"enablehscroll": 1,
		"enablevscroll": 1,
		"devicewidth": 0.0,
		"description": "",
		"digest": "",
		"tags": "",
		"style": "",
		"subpatcher_template": "",
		"boxes": [
			{
				"box": {
					"id": "obj-22",
					"maxclass": "message",
					"numinlets": 2,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						41.0,
						91.0,
						50.0,
						20.0
					],
					"style": "",
					"text": "0."
				}
			},
			{
				"box": {
					"id": "obj-12",
					"maxclass": "button",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						"bang"
					],
					"patching_rect": [
						142.0,
						50.0,
						14.0,
						14.0
					],
					"style": ""
				}
			},
			{
				"box": {
					"fontname": "Arial Bold",
					"fontsize": 10.0,
					"id": "obj-11",
					"maxclass": "newobj",
					"numinlets": 2,
					"numoutlets": 2,
					"outlettype": [
						"bang",
						""
					],
					"patching_rect": [
						197.0,
						349.0,
						46.0,
						20.0
					],
					"style": "",
					"text": "sel 1"
				}
			},
			{
				"box": {
					"fontname": "Arial Bold",
					"fontsize": 10.0,
					"id": "obj-13",
					"maxclass": "newobj",
					"numinlets": 2,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patcher": {
						"fileversion": 1,
						"appversion": {
							"major": 7,
							"minor": 0,
							"revision": 6,
							"architecture": "x64",
							"modernui": 1
						},
						"rect": [
							969.0,
							78.0,
							677.0,
							594.0
						],
						"bglocked": 0,
						"openinpresentation": 0,
						"default_fontsize": 10.0,
						"default_fontface": 0,
						"default_fontname": "Arial Bold",
						"gridonopen": 1,
						"gridsize": [
							8.0,
							8.0
						],
						"gridsnaponopen": 1,
						"objectsnaponopen": 1,
						"statusbarvisible": 2,
						"toolbarvisible": 1,
						"lefttoolbarpinned": 0,
						"toptoolbarpinned": 0,
						"righttoolbarpinned": 0,
						"bottomtoolbarpinned": 0,
						"toolbars_unpinned_last_save": 0,
						"tallnewobj": 0,
						"boxanimatetime": 200,
						"enablehscroll": 1,
						"enablevscroll": 1,
						"devicewidth": 0.0,
						"description": "",
						"digest": "",
						"tags": "",
						"style": "",
						"subpatcher_template": "",
						"boxes": [
							{
								"box": {
									"id": "obj-12",
									"maxclass": "toggle",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										"int"
									],
									"parameter_enable": 0,
									"patching_rect": [
										65.0,
										64.0,
										24.0,
										24.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-9",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										19.5,
										296.0,
										180.0,
										20.0
									],
									"style": "",
									"text": "activebgoncolor \"LCD Background\""
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-5",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										"int"
									],
									"patching_rect": [
										146.0,
										64.0,
										22.0,
										20.0
									],
									"style": "",
									"text": "t 1"
								}
							},
							{
								"box": {
									"comment": "",
									"id": "obj-4",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										267.5,
										36.0,
										20.0,
										20.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-3",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										"int"
									],
									"patching_rect": [
										267.5,
										64.0,
										22.0,
										20.0
									],
									"style": "",
									"text": "t 0"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-2",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										214.0,
										296.0,
										170.0,
										20.0
									],
									"style": "",
									"text": "activebgoncolor \"LCD Text / Icon\""
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-8",
									"maxclass": "newobj",
									"numinlets": 3,
									"numoutlets": 3,
									"outlettype": [
										"bang",
										"bang",
										""
									],
									"patching_rect": [
										146.0,
										215.0,
										100.0,
										20.0
									],
									"style": "",
									"text": "sel 0 1"
								}
							},
							{
								"box": {
									"id": "obj-6",
									"maxclass": "toggle",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										"int"
									],
									"parameter_enable": 0,
									"patching_rect": [
										146.0,
										169.0,
										20.0,
										20.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-16",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										"bang"
									],
									"patching_rect": [
										146.0,
										99.5,
										64.0,
										20.0
									],
									"style": "",
									"text": "qmetro 200"
								}
							},
							{
								"box": {
									"comment": "",
									"id": "obj-60",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										"bang"
									],
									"patching_rect": [
										146.0,
										31.0,
										20.0,
										20.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"comment": "",
									"id": "obj-61",
									"maxclass": "outlet",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										146.0,
										334.0,
										20.0,
										20.0
									],
									"style": ""
								}
							}
						],
						"lines": [
							{
								"patchline": {
									"destination": [
										"obj-16",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-12",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-6",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-16",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-61",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-2",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-16",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-3",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-3",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-4",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-16",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-5",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-8",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-6",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-5",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-60",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-2",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-8",
										1
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-9",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-8",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-61",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-9",
										0
									]
								}
							}
						],
						"bgcolor": [
							0.094118,
							0.094118,
							0.094118,
							1.0
						]
					},
					"patching_rect": [
						197.0,
						380.0,
						46.0,
						20.0
					],
					"saved_object_attributes": {
						"description": "",
						"digest": "",
						"fontname": "Arial Bold",
						"fontsize": 10.0,
						"globalpatchername": "",
						"style": "",
						"tags": ""
					},
					"style": "",
					"text": "p color"
				}
			},
			{
				"box": {
					"fontname": "Arial Bold",
					"fontsize": 10.0,
					"id": "obj-4",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patcher": {
						"fileversion": 1,
						"appversion": {
							"major": 7,
							"minor": 0,
							"revision": 6,
							"architecture": "x64",
							"modernui": 1
						},
						"rect": [
							661.0,
							251.0,
							640.0,
							480.0
						],
						"bglocked": 0,
						"openinpresentation": 0,
						"default_fontsize": 10.0,
						"default_fontface": 0,
						"default_fontname": "Arial Bold",
						"gridonopen": 1,
						"gridsize": [
							8.0,
							8.0
						],
						"gridsnaponopen": 1,
						"objectsnaponopen": 1,
						"statusbarvisible": 2,
						"toolbarvisible": 1,
						"lefttoolbarpinned": 0,
						"toptoolbarpinned": 0,
						"righttoolbarpinned": 0,
						"bottomtoolbarpinned": 0,
						"toolbars_unpinned_last_save": 0,
						"tallnewobj": 0,
						"boxanimatetime": 200,
						"enablehscroll": 1,
						"enablevscroll": 1,
						"devicewidth": 0.0,
						"description": "",
						"digest": "",
						"tags": "",
						"style": "",
						"subpatcher_template": "",
						"boxes": [
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-18",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										50.0,
										100.0,
										19.0,
										20.0
									],
									"style": "",
									"text": "t l"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-17",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										98.393311,
										144.433533,
										54.0,
										20.0
									],
									"style": "",
									"text": "texton $1"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-10",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										50.0,
										144.433533,
										42.0,
										20.0
									],
									"style": "",
									"text": "text $1"
								}
							},
							{
								"box": {
									"comment": "",
									"id": "obj-20",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										50.0,
										40.0,
										25.0,
										25.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"comment": "",
									"id": "obj-22",
									"maxclass": "outlet",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										69.196655,
										220.433533,
										25.0,
										25.0
									],
									"style": ""
								}
							}
						],
						"lines": [
							{
								"patchline": {
									"destination": [
										"obj-22",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-10",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-22",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-17",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-10",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-18",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-17",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-18",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-18",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-20",
										0
									]
								}
							}
						],
						"bgcolor": [
							0.094118,
							0.094118,
							0.094118,
							1.0
						]
					},
					"patching_rect": [
						197.0,
						257.0,
						54.0,
						20.0
					],
					"saved_object_attributes": {
						"description": "",
						"digest": "",
						"fontname": "Arial Bold",
						"fontsize": 10.0,
						"globalpatchername": "",
						"style": "",
						"tags": ""
					},
					"style": "",
					"text": "p setText"
				}
			},
			{
				"box": {
					"fontname": "Arial Bold",
					"fontsize": 10.0,
					"id": "obj-9",
					"maxclass": "newobj",
					"numinlets": 1,
					"numoutlets": 2,
					"outlettype": [
						"",
						""
					],
					"patcher": {
						"fileversion": 1,
						"appversion": {
							"major": 7,
							"minor": 0,
							"revision": 6,
							"architecture": "x64",
							"modernui": 1
						},
						"rect": [
							629.0,
							78.0,
							1017.0,
							733.0
						],
						"bglocked": 0,
						"openinpresentation": 0,
						"default_fontsize": 10.0,
						"default_fontface": 0,
						"default_fontname": "Arial Bold",
						"gridonopen": 1,
						"gridsize": [
							8.0,
							8.0
						],
						"gridsnaponopen": 1,
						"objectsnaponopen": 1,
						"statusbarvisible": 2,
						"toolbarvisible": 1,
						"lefttoolbarpinned": 0,
						"toptoolbarpinned": 0,
						"righttoolbarpinned": 0,
						"bottomtoolbarpinned": 0,
						"toolbars_unpinned_last_save": 0,
						"tallnewobj": 0,
						"boxanimatetime": 200,
						"enablehscroll": 1,
						"enablevscroll": 1,
						"devicewidth": 0.0,
						"description": "",
						"digest": "",
						"tags": "",
						"style": "",
						"subpatcher_template": "",
						"boxes": [
							{
								"box": {
									"comment": "deactivate unmap button",
									"id": "obj-19",
									"maxclass": "outlet",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										297.5,
										231.0,
										18.0,
										18.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-8",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 2,
									"outlettype": [
										"bang",
										""
									],
									"patching_rect": [
										200.0,
										152.0,
										116.5,
										20.0
									],
									"style": "",
									"text": "sel 1"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-2",
									"linecount": 6,
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										403.0,
										8.0,
										98.0,
										74.0
									],
									"style": "",
									"text": "Compare incoming text to Map: toggle Unmap visibility and Map button highlight",
									"textcolor": [
										1.0,
										1.0,
										1.0,
										0.6
									]
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-46",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										56.0,
										224.0,
										47.0,
										20.0
									],
									"style": "",
									"text": "active 1"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-31",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										125.75,
										224.0,
										47.0,
										20.0
									],
									"style": "",
									"text": "active 0"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-17",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"int",
										"bang"
									],
									"patching_rect": [
										110.25,
										176.0,
										34.5,
										20.0
									],
									"style": "",
									"text": "t 0 b"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-16",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"bang",
										"int"
									],
									"patching_rect": [
										56.0,
										176.0,
										32.5,
										20.0
									],
									"style": "",
									"text": "t b 1"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-13",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 2,
									"outlettype": [
										"bang",
										""
									],
									"patching_rect": [
										56.0,
										141.0,
										43.0,
										20.0
									],
									"style": "",
									"text": "sel 0"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-1",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 2,
									"outlettype": [
										"",
										""
									],
									"patching_rect": [
										56.0,
										104.0,
										86.0,
										20.0
									],
									"style": "",
									"text": "zl compare Map"
								}
							},
							{
								"box": {
									"comment": "map button toggle text",
									"id": "obj-35",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										56.0,
										8.0,
										18.0,
										18.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"comment": "change map button color",
									"id": "obj-37",
									"maxclass": "outlet",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										69.0,
										438.0,
										18.0,
										18.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-295",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										77.0,
										269.0,
										30.0,
										20.0
									],
									"style": "",
									"text": "t b"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-296",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										128.0,
										317.0,
										51.0,
										20.0
									],
									"style": "",
									"text": "hidden 0"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-297",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										41.0,
										317.0,
										77.0,
										20.0
									],
									"style": "",
									"text": "ignoreclick 0"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-298",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										149.0,
										269.0,
										30.0,
										20.0
									],
									"style": "",
									"text": "t b"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-299",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										205.0,
										317.0,
										54.0,
										20.0
									],
									"style": "",
									"text": "hidden 1"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-300",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										285.0,
										317.0,
										77.0,
										20.0
									],
									"style": "",
									"text": "ignoreclick 1"
								}
							}
						],
						"lines": [
							{
								"patchline": {
									"destination": [
										"obj-13",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-1",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-8",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-1",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-16",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-13",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-17",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-13",
										1
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-46",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-16",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-31",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-17",
										1
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-1",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-35",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-19",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-8",
										1
									]
								}
							},
							{
								"patchline": {
									"source": [
										"obj-46",
										0
									],
									"destination": [
										"obj-295",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-295",
										0
									],
									"destination": [
										"obj-296",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-296",
										0
									],
									"destination": [
										"obj-37",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-295",
										0
									],
									"destination": [
										"obj-297",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-297",
										0
									],
									"destination": [
										"obj-37",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-31",
										0
									],
									"destination": [
										"obj-298",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-298",
										0
									],
									"destination": [
										"obj-299",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-299",
										0
									],
									"destination": [
										"obj-37",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-298",
										0
									],
									"destination": [
										"obj-300",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-300",
										0
									],
									"destination": [
										"obj-37",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							}
						],
						"bgcolor": [
							0.094118,
							0.094118,
							0.094118,
							1.0
						]
					},
					"patching_rect": [
						29.0,
						257.0,
						133.5,
						20.0
					],
					"saved_object_attributes": {
						"description": "",
						"digest": "",
						"fontname": "Arial Bold",
						"fontsize": 10.0,
						"globalpatchername": "",
						"style": "",
						"tags": ""
					},
					"style": "",
					"text": "p changeButtonStates"
				}
			},
			{
				"box": {
					"activebgcolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"activebgoncolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"activetextcolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"activetextoncolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"annotation": "Unmaps the currently mapped parameter.",
					"bgcolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"bgoncolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"bordercolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"focusbordercolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"id": "obj-15",
					"maxclass": "live.text",
					"numinlets": 1,
					"numoutlets": 2,
					"outlettype": [
						"",
						""
					],
					"parameter_enable": 1,
					"patching_rect": [
						140.0,
						129.5,
						34.807388,
						15.0
					],
					"presentation": 1,
					"presentation_rect": [
						84.0,
						1.0,
						15.0,
						15.0
					],
					"saved_attribute_attributes": {
						"valueof": {
							"parameter_linknames": 1,
							"parameter_longname": "Unmap[8]",
							"parameter_shortname": "unmap",
							"parameter_type": 2,
							"parameter_mmax": 1.0,
							"parameter_enum": [
								"val1",
								"val2"
							],
							"parameter_invisible": 2,
							"parameter_annotation_name": "Unmap"
						},
						"lcdcolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"textcolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"activetextcolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"bordercolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"focusbordercolor": {
							"expression": "themecolor.live_lcd_control_fg"
						}
					},
					"text": "X",
					"textcolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"texton": "x",
					"varname": "Unmap[8]",
					"mode": 0,
					"hidden": 1,
					"appearance": 2,
					"fontsize": 6.0,
					"usepicture": 1,
					"pictures": [
						"multimap-unmap.svg",
						"multimap-unmap.svg"
					],
					"remapsvgcolors": 1,
					"usesvgviewbox": 1,
					"lcdbgcolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"inactivelcdcolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"lcdcolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					]
				}
			},
			{
				"box": {
					"activebgcolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"activebgoncolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"activetextcolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"annotation": "When Map is turned on, the next Live parameter clicked on will be selected as a target and the menus wil be modified accordingly. ",
					"automation": "off",
					"automationon": "on",
					"bgcolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"bgoncolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"bordercolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"focusbordercolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"id": "obj-19",
					"maxclass": "live.text",
					"numinlets": 1,
					"numoutlets": 2,
					"outlettype": [
						"",
						""
					],
					"parameter_enable": 1,
					"patching_rect": [
						197.0,
						306.0,
						92.786621,
						16.0
					],
					"presentation": 1,
					"presentation_rect": [
						1.0,
						1.0,
						80.0,
						15.0
					],
					"prototypename": "onoff",
					"saved_attribute_attributes": {
						"valueof": {
							"parameter_linknames": 1,
							"parameter_longname": "Map[8]",
							"parameter_shortname": "Map",
							"parameter_type": 2,
							"parameter_mmax": 1.0,
							"parameter_enum": [
								"off",
								"on"
							],
							"parameter_initial": [
								0.0
							],
							"parameter_speedlim": 0.0,
							"parameter_defer": 1,
							"parameter_invisible": 2,
							"parameter_annotation_name": "Map"
						},
						"textcolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"activetextcolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"activetextoncolor": {
							"expression": "themecolor.live_lcd_bg"
						},
						"activebgoncolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"bordercolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"focusbordercolor": {
							"expression": "themecolor.live_lcd_control_fg"
						}
					},
					"text": "Map",
					"textcolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"texton": "Map",
					"varname": "Map[8]",
					"activetextoncolor": [
						0.0,
						0.0,
						0.0,
						1.0
					]
				}
			},
			{
				"box": {
					"fontname": "Arial Bold",
					"fontsize": 10.0,
					"id": "obj-29",
					"maxclass": "newobj",
					"numinlets": 4,
					"numoutlets": 4,
					"outlettype": [
						"",
						"",
						"",
						""
					],
					"patcher": {
						"fileversion": 1,
						"appversion": {
							"major": 7,
							"minor": 0,
							"revision": 6,
							"architecture": "x64",
							"modernui": 1
						},
						"rect": [
							34.0,
							95.0,
							1444.0,
							853.0
						],
						"bglocked": 0,
						"openinpresentation": 0,
						"default_fontsize": 10.0,
						"default_fontface": 0,
						"default_fontname": "Arial Bold",
						"gridonopen": 1,
						"gridsize": [
							8.0,
							8.0
						],
						"gridsnaponopen": 1,
						"objectsnaponopen": 1,
						"statusbarvisible": 2,
						"toolbarvisible": 1,
						"lefttoolbarpinned": 0,
						"toptoolbarpinned": 0,
						"righttoolbarpinned": 0,
						"bottomtoolbarpinned": 0,
						"toolbars_unpinned_last_save": 0,
						"tallnewobj": 0,
						"boxanimatetime": 200,
						"enablehscroll": 1,
						"enablevscroll": 1,
						"devicewidth": 0.0,
						"description": "",
						"digest": "",
						"tags": "",
						"style": "",
						"subpatcher_template": "",
						"boxes": [
							{
								"box": {
									"id": "obj-62",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										139.0,
										88.0,
										52.0,
										20.0
									],
									"style": "",
									"text": "deferlow"
								}
							},
							{
								"box": {
									"id": "obj-65",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										100.0,
										310.0,
										50.0,
										20.0
									],
									"style": "",
									"text": "0."
								}
							},
							{
								"box": {
									"id": "obj-63",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										213.5,
										227.0,
										50.0,
										20.0
									],
									"style": "",
									"text": "0."
								}
							},
							{
								"box": {
									"fontface": 0,
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-61",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"int",
										"bang"
									],
									"patching_rect": [
										200.0,
										167.0,
										31.0,
										20.0
									],
									"style": "",
									"text": "t 1 b"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-58",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										200.0,
										310.0,
										32.5,
										20.0
									],
									"style": "",
									"text": "gate"
								}
							},
							{
								"box": {
									"comment": "map button toggle text",
									"id": "obj-39",
									"maxclass": "outlet",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										648.0,
										397.0,
										50.0,
										50.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-18",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 2,
									"outlettype": [
										"",
										""
									],
									"patching_rect": [
										332.0,
										248.0,
										84.0,
										20.0
									],
									"saved_object_attributes": {
										"_persistence": 1
									},
									"style": "",
									"text": "live.observer id"
								}
							},
							{
								"box": {
									"comment": "",
									"id": "obj-10",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										356.0,
										6.0,
										52.0,
										52.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"comment": "deactivate Map Button",
									"id": "obj-4",
									"maxclass": "outlet",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										574.0,
										397.0,
										50.0,
										50.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"comment": "map button toggle text",
									"id": "obj-1",
									"maxclass": "outlet",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										351.0,
										398.0,
										46.0,
										46.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"comment": "map button toggle text",
									"id": "obj-9",
									"maxclass": "outlet",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										500.0,
										395.0,
										52.0,
										52.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"color": [
										0.984314,
										0.819608,
										0.05098,
										1.0
									],
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-2",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 3,
									"outlettype": [
										"bang",
										"int",
										"int"
									],
									"patching_rect": [
										200.0,
										39.0,
										116.0,
										20.0
									],
									"style": "",
									"text": "live.thisdevice"
								}
							},
							{
								"box": {
									"color": [
										0.984314,
										0.819608,
										0.05098,
										1.0
									],
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-121",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 0,
									"patching_rect": [
										100.0,
										422.0,
										91.0,
										20.0
									],
									"saved_object_attributes": {
										"_persistence": 1
									},
									"style": "",
									"text": "live.remote~"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-57",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patcher": {
										"fileversion": 1,
										"appversion": {
											"major": 7,
											"minor": 0,
											"revision": 6,
											"architecture": "x64",
											"modernui": 1
										},
										"rect": [
											812.0,
											159.0,
											417.0,
											591.0
										],
										"bglocked": 0,
										"openinpresentation": 0,
										"default_fontsize": 10.0,
										"default_fontface": 0,
										"default_fontname": "Arial Bold",
										"gridonopen": 1,
										"gridsize": [
											8.0,
											8.0
										],
										"gridsnaponopen": 1,
										"objectsnaponopen": 1,
										"statusbarvisible": 2,
										"toolbarvisible": 1,
										"lefttoolbarpinned": 0,
										"toptoolbarpinned": 0,
										"righttoolbarpinned": 0,
										"bottomtoolbarpinned": 0,
										"toolbars_unpinned_last_save": 0,
										"tallnewobj": 0,
										"boxanimatetime": 200,
										"enablehscroll": 1,
										"enablevscroll": 1,
										"devicewidth": 0.0,
										"description": "",
										"digest": "",
										"tags": "",
										"style": "",
										"subpatcher_template": "",
										"boxes": [
											{
												"box": {
													"fontname": "Arial Bold",
													"fontsize": 10.0,
													"id": "obj-1",
													"maxclass": "newobj",
													"numinlets": 1,
													"numoutlets": 1,
													"outlettype": [
														""
													],
													"patching_rect": [
														64.0,
														155.0,
														52.0,
														20.0
													],
													"style": "",
													"text": "deferlow"
												}
											},
											{
												"box": {
													"fontname": "Arial Bold",
													"fontsize": 10.0,
													"id": "obj-8",
													"maxclass": "newobj",
													"numinlets": 1,
													"numoutlets": 3,
													"outlettype": [
														"",
														"",
														""
													],
													"patching_rect": [
														103.0,
														52.0,
														212.0,
														20.0
													],
													"style": "",
													"text": "live.path live_set view selected_parameter"
												}
											},
											{
												"box": {
													"fontname": "Arial Bold",
													"fontsize": 10.0,
													"id": "obj-29",
													"maxclass": "newobj",
													"numinlets": 1,
													"numoutlets": 1,
													"outlettype": [
														"int"
													],
													"patcher": {
														"fileversion": 1,
														"appversion": {
															"major": 7,
															"minor": 0,
															"revision": 6,
															"architecture": "x64",
															"modernui": 1
														},
														"rect": [
															325.0,
															344.0,
															470.0,
															378.0
														],
														"bglocked": 0,
														"openinpresentation": 0,
														"default_fontsize": 10.0,
														"default_fontface": 0,
														"default_fontname": "Arial Bold",
														"gridonopen": 1,
														"gridsize": [
															8.0,
															8.0
														],
														"gridsnaponopen": 1,
														"objectsnaponopen": 1,
														"statusbarvisible": 2,
														"toolbarvisible": 1,
														"lefttoolbarpinned": 0,
														"toptoolbarpinned": 0,
														"righttoolbarpinned": 0,
														"bottomtoolbarpinned": 0,
														"toolbars_unpinned_last_save": 0,
														"tallnewobj": 0,
														"boxanimatetime": 200,
														"enablehscroll": 1,
														"enablevscroll": 1,
														"devicewidth": 0.0,
														"description": "",
														"digest": "",
														"tags": "",
														"style": "",
														"subpatcher_template": "",
														"boxes": [
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-23",
																	"maxclass": "newobj",
																	"numinlets": 1,
																	"numoutlets": 1,
																	"outlettype": [
																		"int"
																	],
																	"patching_rect": [
																		48.0,
																		224.0,
																		22.0,
																		18.0
																	],
																	"style": "",
																	"text": "t 1"
																}
															},
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-22",
																	"maxclass": "newobj",
																	"numinlets": 2,
																	"numoutlets": 2,
																	"outlettype": [
																		"bang",
																		""
																	],
																	"patching_rect": [
																		24.0,
																		200.0,
																		43.0,
																		18.0
																	],
																	"style": "",
																	"text": "sel 1"
																}
															},
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-19",
																	"maxclass": "newobj",
																	"numinlets": 1,
																	"numoutlets": 1,
																	"outlettype": [
																		"int"
																	],
																	"patching_rect": [
																		24.0,
																		224.0,
																		22.0,
																		18.0
																	],
																	"style": "",
																	"text": "t 0"
																}
															},
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-16",
																	"maxclass": "newobj",
																	"numinlets": 1,
																	"numoutlets": 1,
																	"outlettype": [
																		"int"
																	],
																	"patching_rect": [
																		24.0,
																		256.0,
																		19.0,
																		18.0
																	],
																	"style": "",
																	"text": "t i"
																}
															},
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-11",
																	"maxclass": "newobj",
																	"numinlets": 2,
																	"numoutlets": 2,
																	"outlettype": [
																		"",
																		""
																	],
																	"patching_rect": [
																		24.0,
																		176.0,
																		63.0,
																		18.0
																	],
																	"style": "",
																	"text": "zl compare"
																}
															},
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-12",
																	"maxclass": "message",
																	"numinlets": 2,
																	"numoutlets": 1,
																	"outlettype": [
																		""
																	],
																	"patching_rect": [
																		128.0,
																		128.0,
																		47.0,
																		16.0
																	],
																	"style": "",
																	"text": "getpath"
																}
															},
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-15",
																	"maxclass": "newobj",
																	"numinlets": 2,
																	"numoutlets": 1,
																	"outlettype": [
																		""
																	],
																	"patching_rect": [
																		128.0,
																		152.0,
																		62.0,
																		18.0
																	],
																	"saved_object_attributes": {
																		"_persistence": 0
																	},
																	"style": "",
																	"text": "live.object"
																}
															},
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-20",
																	"maxclass": "newobj",
																	"numinlets": 1,
																	"numoutlets": 3,
																	"outlettype": [
																		"",
																		"",
																		""
																	],
																	"patching_rect": [
																		94.0,
																		76.0,
																		172.0,
																		18.0
																	],
																	"style": "",
																	"text": "live.path live_set view this_device"
																}
															},
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-10",
																	"maxclass": "newobj",
																	"numinlets": 1,
																	"numoutlets": 2,
																	"outlettype": [
																		"bang",
																		""
																	],
																	"patching_rect": [
																		24.0,
																		72.0,
																		58.5,
																		18.0
																	],
																	"style": "",
																	"text": "t b l"
																}
															},
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-8",
																	"maxclass": "newobj",
																	"numinlets": 2,
																	"numoutlets": 2,
																	"outlettype": [
																		"",
																		""
																	],
																	"patching_rect": [
																		24.0,
																		152.0,
																		52.0,
																		18.0
																	],
																	"style": "",
																	"text": "zl ecils 2"
																}
															},
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-7",
																	"maxclass": "message",
																	"numinlets": 2,
																	"numoutlets": 1,
																	"outlettype": [
																		""
																	],
																	"patching_rect": [
																		24.0,
																		104.0,
																		47.0,
																		16.0
																	],
																	"style": "",
																	"text": "getpath"
																}
															},
															{
																"box": {
																	"fontname": "Arial Bold",
																	"fontsize": 10.0,
																	"id": "obj-6",
																	"maxclass": "newobj",
																	"numinlets": 2,
																	"numoutlets": 1,
																	"outlettype": [
																		""
																	],
																	"patching_rect": [
																		23.5,
																		128.0,
																		59.0,
																		18.0
																	],
																	"saved_object_attributes": {
																		"_persistence": 0
																	},
																	"style": "",
																	"text": "live.object"
																}
															},
															{
																"box": {
																	"comment": "parameter id ",
																	"id": "obj-26",
																	"maxclass": "inlet",
																	"numinlets": 0,
																	"numoutlets": 1,
																	"outlettype": [
																		""
																	],
																	"patching_rect": [
																		24.0,
																		32.0,
																		18.0,
																		18.0
																	],
																	"style": ""
																}
															},
															{
																"box": {
																	"comment": "0 = map to this device, 1 = other device",
																	"id": "obj-28",
																	"maxclass": "outlet",
																	"numinlets": 1,
																	"numoutlets": 0,
																	"patching_rect": [
																		24.0,
																		312.0,
																		18.0,
																		18.0
																	],
																	"style": ""
																}
															}
														],
														"lines": [
															{
																"patchline": {
																	"destination": [
																		"obj-12",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-10",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-6",
																		1
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-10",
																		1
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-7",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-10",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-22",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-11",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-15",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-12",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-11",
																		1
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-15",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-28",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-16",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-16",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-19",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-12",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-20",
																		1
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-15",
																		1
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-20",
																		1
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-19",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-22",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-23",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-22",
																		1
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-16",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-23",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-10",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-26",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-8",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-6",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-6",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-7",
																		0
																	]
																}
															},
															{
																"patchline": {
																	"destination": [
																		"obj-11",
																		0
																	],
																	"disabled": 0,
																	"hidden": 0,
																	"source": [
																		"obj-8",
																		0
																	]
																}
															}
														],
														"bgcolor": [
															0.094118,
															0.094118,
															0.094118,
															1.0
														]
													},
													"patching_rect": [
														153.0,
														288.0,
														112.0,
														20.0
													],
													"saved_object_attributes": {
														"description": "",
														"digest": "",
														"fontname": "Arial Bold",
														"fontsize": 10.0,
														"globalpatchername": "",
														"style": "",
														"tags": ""
													},
													"style": "",
													"text": "p dontMapToYourself"
												}
											},
											{
												"box": {
													"fontname": "Arial Bold",
													"fontsize": 10.0,
													"id": "obj-24",
													"maxclass": "newobj",
													"numinlets": 2,
													"numoutlets": 1,
													"outlettype": [
														""
													],
													"patching_rect": [
														83.0,
														494.0,
														48.0,
														20.0
													],
													"style": "",
													"text": "gate 1 1"
												}
											},
											{
												"box": {
													"fontname": "Arial Bold",
													"fontsize": 10.0,
													"id": "obj-25",
													"linecount": 4,
													"maxclass": "comment",
													"numinlets": 1,
													"numoutlets": 0,
													"patching_rect": [
														184.0,
														128.0,
														188.0,
														51.0
													],
													"style": "",
													"text": "When Map is turned on, the next Live parameter clicked on will be selected as a target and the menus wil be modified accordingly. ",
													"textcolor": [
														1.0,
														1.0,
														1.0,
														0.6
													]
												}
											},
											{
												"box": {
													"comment": "id from mapped param",
													"id": "obj-4",
													"maxclass": "outlet",
													"numinlets": 1,
													"numoutlets": 0,
													"patching_rect": [
														83.0,
														526.0,
														18.0,
														18.0
													],
													"prototypename": "M4L.Arial10",
													"style": ""
												}
											},
											{
												"box": {
													"fontname": "Arial Bold",
													"fontsize": 10.0,
													"id": "obj-5",
													"maxclass": "comment",
													"numinlets": 1,
													"numoutlets": 0,
													"patching_rect": [
														75.0,
														550.0,
														39.0,
														18.0
													],
													"style": "",
													"text": "Set ID",
													"textcolor": [
														1.0,
														1.0,
														1.0,
														0.6
													]
												}
											},
											{
												"box": {
													"fontname": "Arial Bold",
													"fontsize": 10.0,
													"id": "obj-3",
													"maxclass": "newobj",
													"numinlets": 2,
													"numoutlets": 2,
													"outlettype": [
														"",
														""
													],
													"patching_rect": [
														64.0,
														188.0,
														67.0,
														20.0
													],
													"style": "",
													"text": "substitute 0"
												}
											},
											{
												"box": {
													"fontname": "Arial Bold",
													"fontsize": 10.0,
													"id": "obj-38",
													"maxclass": "newobj",
													"numinlets": 2,
													"numoutlets": 1,
													"outlettype": [
														""
													],
													"patching_rect": [
														64.0,
														113.0,
														32.5,
														20.0
													],
													"style": "",
													"text": "gate"
												}
											},
											{
												"box": {
													"id": "obj-34",
													"maxclass": "toggle",
													"numinlets": 1,
													"numoutlets": 1,
													"outlettype": [
														"int"
													],
													"parameter_enable": 0,
													"patching_rect": [
														64.0,
														64.0,
														18.0,
														18.0
													],
													"style": ""
												}
											},
											{
												"box": {
													"fontname": "Arial Bold",
													"fontsize": 10.0,
													"id": "obj-32",
													"maxclass": "comment",
													"numinlets": 1,
													"numoutlets": 0,
													"patching_rect": [
														56.0,
														8.0,
														38.0,
														18.0
													],
													"style": "",
													"text": "Map",
													"textcolor": [
														1.0,
														1.0,
														1.0,
														0.6
													]
												}
											},
											{
												"box": {
													"comment": "activate Mapping",
													"id": "obj-27",
													"maxclass": "inlet",
													"numinlets": 0,
													"numoutlets": 1,
													"outlettype": [
														""
													],
													"patching_rect": [
														64.0,
														32.0,
														18.0,
														18.0
													],
													"prototypename": "M4L.Arial10",
													"style": ""
												}
											}
										],
										"lines": [
											{
												"patchline": {
													"destination": [
														"obj-3",
														0
													],
													"disabled": 0,
													"hidden": 0,
													"source": [
														"obj-1",
														0
													]
												}
											},
											{
												"patchline": {
													"destination": [
														"obj-4",
														0
													],
													"disabled": 0,
													"hidden": 0,
													"source": [
														"obj-24",
														0
													]
												}
											},
											{
												"patchline": {
													"destination": [
														"obj-34",
														0
													],
													"disabled": 0,
													"hidden": 0,
													"source": [
														"obj-27",
														0
													]
												}
											},
											{
												"patchline": {
													"destination": [
														"obj-24",
														0
													],
													"disabled": 0,
													"hidden": 0,
													"midpoints": [
														162.5,
														475.5,
														92.5,
														475.5
													],
													"source": [
														"obj-29",
														0
													]
												}
											},
											{
												"patchline": {
													"destination": [
														"obj-24",
														1
													],
													"disabled": 0,
													"hidden": 0,
													"source": [
														"obj-3",
														1
													]
												}
											},
											{
												"patchline": {
													"destination": [
														"obj-29",
														0
													],
													"disabled": 0,
													"hidden": 0,
													"source": [
														"obj-3",
														1
													]
												}
											},
											{
												"patchline": {
													"destination": [
														"obj-38",
														0
													],
													"disabled": 0,
													"hidden": 0,
													"source": [
														"obj-34",
														0
													]
												}
											},
											{
												"patchline": {
													"destination": [
														"obj-1",
														0
													],
													"disabled": 0,
													"hidden": 0,
													"source": [
														"obj-38",
														0
													]
												}
											},
											{
												"patchline": {
													"destination": [
														"obj-38",
														1
													],
													"disabled": 0,
													"hidden": 0,
													"source": [
														"obj-8",
														1
													]
												}
											}
										],
										"bgcolor": [
											0.094118,
											0.094118,
											0.094118,
											1.0
										]
									},
									"patching_rect": [
										425.0,
										248.0,
										69.0,
										20.0
									],
									"saved_object_attributes": {
										"description": "",
										"digest": "",
										"fontname": "Arial Bold",
										"fontsize": 10.0,
										"globalpatchername": "",
										"style": "",
										"tags": ""
									},
									"style": "",
									"text": "patcher Map"
								}
							},
							{
								"box": {
									"comment": "scaled signal",
									"id": "obj-12",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										"float"
									],
									"patching_rect": [
										89.0,
										11.0,
										52.0,
										52.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"comment": "Map Toggle",
									"id": "obj-20",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										500.0,
										11.0,
										52.0,
										52.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"id": "obj-285",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										627.0,
										6.0,
										52.0,
										52.0
									]
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-286",
									"maxclass": "newobj",
									"numinlets": 8,
									"numoutlets": 8,
									"outlettype": [
										"",
										"",
										"",
										"",
										"",
										"",
										"",
										""
									],
									"patching_rect": [
										351.0,
										309.0,
										280.0,
										20.0
									],
									"style": "",
									"text": "js SlotStore.js"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-287",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										500.0,
										248.0,
										130.0,
										20.0
									],
									"style": "",
									"text": "r ---mapmods_hub_reply"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-288",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										388.0,
										347.0,
										130.0,
										20.0
									],
									"style": "",
									"text": "s ---mapmods_hub"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-290",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										648.0,
										248.0,
										118.0,
										20.0
									],
									"style": "",
									"text": "r ---mapmods_tracks"
								}
							}
						],
						"lines": [
							{
								"patchline": {
									"source": [
										"obj-2",
										0
									],
									"destination": [
										"obj-61",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"order": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-2",
										0
									],
									"destination": [
										"obj-62",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"order": 1
								}
							},
							{
								"patchline": {
									"source": [
										"obj-61",
										0
									],
									"destination": [
										"obj-58",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-61",
										1
									],
									"destination": [
										"obj-63",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-62",
										0
									],
									"destination": [
										"obj-65",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-12",
										0
									],
									"destination": [
										"obj-58",
										1
									],
									"disabled": 0,
									"hidden": 0,
									"order": 1
								}
							},
							{
								"patchline": {
									"source": [
										"obj-12",
										0
									],
									"destination": [
										"obj-63",
										1
									],
									"disabled": 0,
									"hidden": 0,
									"order": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-12",
										0
									],
									"destination": [
										"obj-65",
										1
									],
									"disabled": 0,
									"hidden": 0,
									"order": 2
								}
							},
							{
								"patchline": {
									"source": [
										"obj-63",
										0
									],
									"destination": [
										"obj-58",
										1
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-58",
										0
									],
									"destination": [
										"obj-121",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-65",
										0
									],
									"destination": [
										"obj-121",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-286",
										0
									],
									"destination": [
										"obj-18",
										1
									],
									"disabled": 0,
									"hidden": 0,
									"midpoints": [
										360.5,
										330.0,
										318.0,
										330.0,
										318.0,
										234.0,
										406.5,
										234.0
									],
									"order": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-286",
										0
									],
									"destination": [
										"obj-1",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"order": 1
								}
							},
							{
								"patchline": {
									"source": [
										"obj-18",
										0
									],
									"destination": [
										"obj-286",
										1
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-57",
										0
									],
									"destination": [
										"obj-286",
										2
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-20",
										0
									],
									"destination": [
										"obj-57",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"order": 1
								}
							},
							{
								"patchline": {
									"source": [
										"obj-20",
										0
									],
									"destination": [
										"obj-286",
										7
									],
									"disabled": 0,
									"hidden": 0,
									"order": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-10",
										0
									],
									"destination": [
										"obj-286",
										3
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-285",
										0
									],
									"destination": [
										"obj-286",
										5
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-287",
										0
									],
									"destination": [
										"obj-286",
										4
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-290",
										0
									],
									"destination": [
										"obj-286",
										6
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-286",
										1
									],
									"destination": [
										"obj-288",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-286",
										5
									],
									"destination": [
										"obj-121",
										1
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-286",
										7
									],
									"destination": [
										"obj-39",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-286",
										4
									],
									"destination": [
										"obj-9",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-286",
										6
									],
									"destination": [
										"obj-4",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							}
						],
						"bgcolor": [
							0.094118,
							0.094118,
							0.094118,
							1.0
						]
					},
					"patching_rect": [
						29.0,
						204.0,
						162.0,
						20.0
					],
					"saved_object_attributes": {
						"description": "",
						"digest": "",
						"fontname": "Arial Bold",
						"fontsize": 10.0,
						"globalpatchername": "",
						"style": "",
						"tags": ""
					},
					"style": "",
					"text": "p Mapping"
				}
			},
			{
				"box": {
					"comment": "",
					"id": "obj-1",
					"maxclass": "inlet",
					"numinlets": 0,
					"numoutlets": 1,
					"outlettype": [
						"float"
					],
					"patching_rect": [
						29.0,
						16.246643,
						18.0,
						18.0
					],
					"style": ""
				}
			},
			{
				"box": {
					"activebgcolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"activetricolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"activetricolor2": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"annotation": "Maximum target parameter value in percent. When Min > Max - the range will be inverted.",
					"bordercolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"focusbordercolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"id": "obj-20",
					"maxclass": "live.numbox",
					"numinlets": 1,
					"numoutlets": 2,
					"outlettype": [
						"",
						"float"
					],
					"parameter_enable": 1,
					"patching_rect": [
						140.0,
						93.0,
						46.0,
						15.0
					],
					"presentation": 1,
					"presentation_rect": [
						141.0,
						1.0,
						40.0,
						15.0
					],
					"prototypename": "amount",
					"saved_attribute_attributes": {
						"valueof": {
							"parameter_linknames": 1,
							"parameter_longname": "Max[8]",
							"parameter_shortname": "Max 1",
							"parameter_type": 1,
							"parameter_mmax": 100.0,
							"parameter_modmode": 4,
							"parameter_initial_enable": 1,
							"parameter_initial": [
								100.0
							],
							"parameter_unitstyle": 5,
							"parameter_units": "%",
							"parameter_speedlim": 0.0,
							"parameter_annotation_name": "Maximum"
						},
						"bgcolor": {
							"expression": "themecolor.live_lcd_bg"
						},
						"activebgcolor": {
							"expression": "themecolor.live_lcd_bg"
						},
						"textcolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"activetricolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"activetricolor2": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"tricolor2": {
							"expression": "themecolor.live_lcd_control_fg"
						}
					},
					"textcolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"tricolor2": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"varname": "Max[8]"
				}
			},
			{
				"box": {
					"activebgcolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"activetricolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"activetricolor2": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"annotation": "Minimum target parameter value in percent. When Min > Max - the range will be inverted.",
					"bordercolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"focusbordercolor": [
						0.0,
						0.0,
						0.0,
						0.0
					],
					"id": "obj-26",
					"maxclass": "live.numbox",
					"numinlets": 1,
					"numoutlets": 2,
					"outlettype": [
						"",
						"float"
					],
					"parameter_enable": 1,
					"patching_rect": [
						93.0,
						93.0,
						46.0,
						15.0
					],
					"presentation": 1,
					"presentation_rect": [
						102.0,
						1.0,
						40.0,
						15.0
					],
					"prototypename": "amount",
					"saved_attribute_attributes": {
						"valueof": {
							"parameter_linknames": 1,
							"parameter_longname": "Min[8]",
							"parameter_shortname": "Min 1",
							"parameter_type": 1,
							"parameter_mmax": 100.0,
							"parameter_modmode": 4,
							"parameter_initial_enable": 1,
							"parameter_initial": [
								0
							],
							"parameter_unitstyle": 5,
							"parameter_units": "%",
							"parameter_speedlim": 0.0,
							"parameter_annotation_name": "Minimum"
						},
						"bgcolor": {
							"expression": "themecolor.live_lcd_bg"
						},
						"activebgcolor": {
							"expression": "themecolor.live_lcd_bg"
						},
						"textcolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"activetricolor": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"activetricolor2": {
							"expression": "themecolor.live_lcd_control_fg"
						},
						"tricolor2": {
							"expression": "themecolor.live_lcd_control_fg"
						}
					},
					"textcolor": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"tricolor2": [
						0.956863,
						0.694118,
						0.4,
						1.0
					],
					"varname": "Min[8]"
				}
			},
			{
				"box": {
					"fontname": "Arial Bold",
					"fontsize": 10.0,
					"id": "obj-28",
					"maxclass": "newobj",
					"numinlets": 4,
					"numoutlets": 2,
					"outlettype": [
						"float",
						"bang"
					],
					"patcher": {
						"fileversion": 1,
						"appversion": {
							"major": 7,
							"minor": 0,
							"revision": 6,
							"architecture": "x64",
							"modernui": 1
						},
						"rect": [
							531.0,
							129.0,
							875.0,
							654.0
						],
						"bglocked": 0,
						"openinpresentation": 0,
						"default_fontsize": 10.0,
						"default_fontface": 0,
						"default_fontname": "Arial Bold",
						"gridonopen": 1,
						"gridsize": [
							8.0,
							8.0
						],
						"gridsnaponopen": 1,
						"objectsnaponopen": 1,
						"statusbarvisible": 2,
						"toolbarvisible": 1,
						"lefttoolbarpinned": 0,
						"toptoolbarpinned": 0,
						"righttoolbarpinned": 0,
						"bottomtoolbarpinned": 0,
						"toolbars_unpinned_last_save": 0,
						"tallnewobj": 0,
						"boxanimatetime": 200,
						"enablehscroll": 1,
						"enablevscroll": 1,
						"devicewidth": 0.0,
						"description": "",
						"digest": "",
						"tags": "",
						"style": "",
						"subpatcher_template": "",
						"boxes": [
							{
								"box": {
									"bgcolor": [
										0.956863,
										0.694118,
										0.4,
										1.0
									],
									"bgcolor2": [
										0.094118,
										0.094118,
										0.094118,
										1.0
									],
									"bgfillcolor_angle": 270.0,
									"bgfillcolor_autogradient": 0.0,
									"bgfillcolor_color": [
										0.094118,
										0.094118,
										0.094118,
										1.0
									],
									"bgfillcolor_color1": [
										0.956863,
										0.694118,
										0.4,
										1.0
									],
									"bgfillcolor_color2": [
										0.094118,
										0.094118,
										0.094118,
										1.0
									],
									"bgfillcolor_proportion": 0.39,
									"bgfillcolor_type": "gradient",
									"gradient": 1,
									"id": "obj-27",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										64.0,
										208.0,
										50.0,
										20.0
									],
									"style": "",
									"text": "0."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-10",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										"float"
									],
									"patching_rect": [
										187.5,
										158.0,
										36.0,
										20.0
									],
									"style": "",
									"text": "/ 100."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-9",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										"float"
									],
									"patching_rect": [
										147.5,
										158.0,
										36.0,
										20.0
									],
									"style": "",
									"text": "/ 100."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-11",
									"maxclass": "newobj",
									"numinlets": 3,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										52.0,
										392.0,
										50.0,
										20.0
									],
									"style": "",
									"text": "clip 0. 1."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-49",
									"maxclass": "newobj",
									"numinlets": 4,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										168.0,
										289.0,
										159.0,
										20.0
									],
									"style": "",
									"text": "pak 0. 1. 0. 1."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-50",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 4,
									"outlettype": [
										"float",
										"float",
										"float",
										"float"
									],
									"patching_rect": [
										168.0,
										324.0,
										169.0,
										20.0
									],
									"style": "",
									"text": "unpack 0. 1. 0. 1."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"format": 6,
									"id": "obj-52",
									"maxclass": "flonum",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"",
										"bang"
									],
									"parameter_enable": 0,
									"patching_rect": [
										187.5,
										134.0,
										39.0,
										20.0
									],
									"prototypename": "Live",
									"style": "",
									"triscale": 0.75
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"format": 6,
									"id": "obj-53",
									"maxclass": "flonum",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"",
										"bang"
									],
									"parameter_enable": 0,
									"patching_rect": [
										147.5,
										134.0,
										39.0,
										20.0
									],
									"prototypename": "Live",
									"style": "",
									"triscale": 0.75
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-55",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										168.0,
										192.0,
										59.0,
										20.0
									],
									"style": "",
									"text": "pak 0. 1."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"format": 6,
									"id": "obj-56",
									"maxclass": "flonum",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"",
										"bang"
									],
									"parameter_enable": 0,
									"patching_rect": [
										168.0,
										400.0,
										39.0,
										20.0
									],
									"prototypename": "Live",
									"style": "",
									"triscale": 0.75
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-57",
									"maxclass": "newobj",
									"numinlets": 6,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										168.0,
										361.0,
										86.5,
										20.0
									],
									"style": "",
									"text": "scale 0. 1. 0. 1."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"format": 6,
									"id": "obj-58",
									"maxclass": "flonum",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"",
										"bang"
									],
									"parameter_enable": 0,
									"patching_rect": [
										264.0,
										400.0,
										39.0,
										20.0
									],
									"prototypename": "Live",
									"style": "",
									"triscale": 0.75
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"format": 6,
									"id": "obj-59",
									"maxclass": "flonum",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"",
										"bang"
									],
									"parameter_enable": 0,
									"patching_rect": [
										308.0,
										243.0,
										39.0,
										20.0
									],
									"prototypename": "Live",
									"style": "",
									"triscale": 0.75
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"format": 6,
									"id": "obj-60",
									"maxclass": "flonum",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"",
										"bang"
									],
									"parameter_enable": 0,
									"patching_rect": [
										261.0,
										243.0,
										39.0,
										20.0
									],
									"prototypename": "Live",
									"style": "",
									"triscale": 0.75
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-61",
									"maxclass": "newobj",
									"numinlets": 6,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										264.0,
										361.0,
										86.5,
										20.0
									],
									"style": "",
									"text": "scale 0. 1. 0. 1."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"format": 6,
									"id": "obj-3",
									"maxclass": "flonum",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"",
										"bang"
									],
									"parameter_enable": 0,
									"patching_rect": [
										168.0,
										472.0,
										56.0,
										20.0
									],
									"prototypename": "Live",
									"style": "",
									"triscale": 0.75
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"format": 6,
									"id": "obj-65",
									"maxclass": "flonum",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"",
										"bang"
									],
									"parameter_enable": 0,
									"patching_rect": [
										240.0,
										530.0,
										50.0,
										20.0
									],
									"prototypename": "Live",
									"style": "",
									"triscale": 0.75
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-66",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										"float"
									],
									"patching_rect": [
										240.0,
										502.0,
										32.5,
										20.0
									],
									"style": "",
									"text": "* -1."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-67",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										168.0,
										435.0,
										115.0,
										20.0
									],
									"style": "",
									"text": "pack 0. 1."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-68",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										"float"
									],
									"patching_rect": [
										240.0,
										472.0,
										32.5,
										20.0
									],
									"style": "",
									"text": "- 0."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-69",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										"float"
									],
									"patching_rect": [
										116.0,
										575.0,
										32.5,
										20.0
									],
									"style": "",
									"text": "+ 0."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-13",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										"float"
									],
									"patching_rect": [
										116.0,
										543.0,
										32.5,
										20.0
									],
									"style": "",
									"text": "* 1."
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-31",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 2,
									"outlettype": [
										"",
										""
									],
									"patching_rect": [
										192.0,
										59.0,
										67.0,
										20.0
									],
									"style": "",
									"text": "substitute 0"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-12",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										180.0,
										13.0,
										54.0,
										18.0
									],
									"style": "",
									"text": "Object ID",
									"textcolor": [
										1.0,
										1.0,
										1.0,
										0.6
									]
								}
							},
							{
								"box": {
									"comment": "object ID",
									"id": "obj-51",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										192.0,
										32.0,
										18.0,
										18.0
									],
									"prototypename": "M4L.Arial10",
									"style": ""
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-133",
									"maxclass": "newobj",
									"numinlets": 3,
									"numoutlets": 3,
									"outlettype": [
										"",
										"",
										""
									],
									"patching_rect": [
										240.0,
										160.0,
										99.0,
										20.0
									],
									"style": "",
									"text": "route min max"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-132",
									"maxclass": "message",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										240.0,
										112.0,
										89.0,
										20.0
									],
									"style": "",
									"text": "get min, get max"
								}
							},
							{
								"box": {
									"color": [
										0.984314,
										0.819608,
										0.05098,
										1.0
									],
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-130",
									"maxclass": "newobj",
									"numinlets": 2,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										240.0,
										136.0,
										59.0,
										20.0
									],
									"saved_object_attributes": {
										"_persistence": 0
									},
									"style": "",
									"text": "live.object"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-129",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"bang",
										""
									],
									"patching_rect": [
										240.0,
										88.0,
										59.0,
										20.0
									],
									"style": "",
									"text": "trigger b l"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-2",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										21.0,
										13.0,
										69.0,
										18.0
									],
									"style": "",
									"text": "Signal [0. 1.]",
									"textcolor": [
										1.0,
										1.0,
										1.0,
										0.6
									]
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-39",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										148.0,
										13.0,
										30.0,
										18.0
									],
									"style": "",
									"text": "Max",
									"textcolor": [
										1.0,
										1.0,
										1.0,
										0.6
									]
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-38",
									"maxclass": "comment",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										108.0,
										13.0,
										28.0,
										18.0
									],
									"style": "",
									"text": "Min",
									"textcolor": [
										1.0,
										1.0,
										1.0,
										0.6
									]
								}
							},
							{
								"box": {
									"comment": "max",
									"id": "obj-6",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										152.0,
										32.0,
										18.0,
										18.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"comment": "min",
									"id": "obj-8",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										112.0,
										32.0,
										18.0,
										18.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"comment": "scaled signal",
									"id": "obj-19",
									"maxclass": "outlet",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										116.0,
										624.0,
										48.0,
										48.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"comment": "signal",
									"id": "obj-22",
									"maxclass": "inlet",
									"numinlets": 0,
									"numoutlets": 1,
									"outlettype": [
										""
									],
									"patching_rect": [
										48.0,
										32.0,
										18.0,
										18.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"id": "obj-301",
									"maxclass": "outlet",
									"numinlets": 1,
									"numoutlets": 0,
									"patching_rect": [
										379.0,
										622.5,
										51.0,
										51.0
									],
									"style": ""
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-302",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"bang",
										"float"
									],
									"patching_rect": [
										240.0,
										192.0,
										40.0,
										20.0
									],
									"style": "",
									"text": "t b f"
								}
							},
							{
								"box": {
									"fontname": "Arial Bold",
									"fontsize": 10.0,
									"id": "obj-303",
									"maxclass": "newobj",
									"numinlets": 1,
									"numoutlets": 2,
									"outlettype": [
										"bang",
										"float"
									],
									"patching_rect": [
										287.0,
										192.0,
										40.0,
										20.0
									],
									"style": "",
									"text": "t b f"
								}
							}
						],
						"lines": [
							{
								"patchline": {
									"destination": [
										"obj-55",
										1
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-10",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-13",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-11",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-130",
										1
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-129",
										1
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-132",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-129",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-69",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-13",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-133",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-130",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-130",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-132",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-11",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-22",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-27",
										1
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-22",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-11",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-27",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-69",
										1
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-3",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-129",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-31",
										1
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-50",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-49",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-57",
										4
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-50",
										3
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-57",
										3
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-50",
										2
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-57",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-50",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-61",
										4
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-50",
										3
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-61",
										3
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-50",
										2
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-61",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-50",
										1
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-31",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-51",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-10",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-52",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-9",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-53",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-49",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-55",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-67",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-56",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-56",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-57",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-67",
										1
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-58",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-49",
										3
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-59",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-27",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-6",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-52",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-6",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-49",
										2
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-60",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-58",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-61",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-13",
										1
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-65",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-65",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-66",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-3",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-67",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-68",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-67",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-66",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-68",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-19",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-69",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-27",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-8",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-53",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-8",
										0
									]
								}
							},
							{
								"patchline": {
									"destination": [
										"obj-55",
										0
									],
									"disabled": 0,
									"hidden": 0,
									"source": [
										"obj-9",
										0
									]
								}
							},
							{
								"patchline": {
									"source": [
										"obj-133",
										0
									],
									"destination": [
										"obj-302",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-302",
										1
									],
									"destination": [
										"obj-60",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-302",
										0
									],
									"destination": [
										"obj-301",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-133",
										1
									],
									"destination": [
										"obj-303",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-303",
										1
									],
									"destination": [
										"obj-59",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							},
							{
								"patchline": {
									"source": [
										"obj-303",
										0
									],
									"destination": [
										"obj-301",
										0
									],
									"disabled": 0,
									"hidden": 0
								}
							}
						],
						"bgcolor": [
							0.094118,
							0.094118,
							0.094118,
							1.0
						]
					},
					"patching_rect": [
						29.0,
						127.0,
						93.0,
						20.0
					],
					"saved_object_attributes": {
						"description": "",
						"digest": "",
						"fontname": "Arial Bold",
						"fontsize": 10.0,
						"globalpatchername": "",
						"style": "",
						"tags": ""
					},
					"style": "",
					"text": "patcher Range~"
				}
			},
			{
				"box": {
					"id": "obj-284",
					"maxclass": "inlet",
					"numinlets": 0,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						190.5,
						16.246643,
						18.0,
						18.0
					]
				}
			},
			{
				"box": {
					"fontname": "Arial Bold",
					"fontsize": 10.0,
					"id": "obj-294",
					"maxclass": "message",
					"numinlets": 2,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"patching_rect": [
						141.0,
						150.5,
						20.0,
						20.0
					],
					"style": "",
					"text": "0"
				}
			},
			{
				"box": {
					"id": "obj-304",
					"maxclass": "outlet",
					"numinlets": 1,
					"numoutlets": 0,
					"patching_rect": [
						53.5,
						167.0,
						25.0,
						25.0
					],
					"style": ""
				}
			}
		],
		"lines": [
			{
				"patchline": {
					"destination": [
						"obj-22",
						1
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-1",
						0
					],
					"order": 0
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-28",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-1",
						0
					],
					"order": 1
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-13",
						1
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-11",
						1
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-13",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-11",
						0
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-20",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-12",
						0
					],
					"order": 0
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-22",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-12",
						0
					],
					"order": 2
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-26",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-12",
						0
					],
					"order": 1
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-19",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-13",
						0
					],
					"midpoints": [
						206.5,
						411.125,
						329.68359375,
						411.125,
						329.68359375,
						289.13671875,
						206.5,
						289.13671875
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-11",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-19",
						0
					],
					"order": 0
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-29",
						2
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-19",
						0
					],
					"midpoints": [
						206.5,
						335.9921875,
						329.2265625,
						335.9921875,
						329.2265625,
						198.0,
						133.83333333333331,
						198.0
					],
					"order": 1
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-28",
						2
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-20",
						0
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-28",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-22",
						0
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-28",
						1
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-26",
						0
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-29",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-28",
						0
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-19",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-29",
						2
					],
					"midpoints": [
						133.83333333333331,
						243.0,
						192.0,
						243.0,
						192.0,
						288.0,
						206.5,
						288.0
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-19",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-29",
						3
					],
					"midpoints": [
						181.5,
						243.0,
						192.0,
						243.0,
						192.0,
						288.0,
						206.5,
						288.0
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-28",
						3
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-29",
						0
					],
					"midpoints": [
						38.5,
						239.24609375,
						317.015625,
						239.24609375,
						317.015625,
						122.71484375,
						132.0,
						122.71484375,
						132.0,
						123.0,
						112.5,
						123.0
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-4",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-29",
						1
					],
					"midpoints": [
						86.16666666666666,
						243.0,
						206.5,
						243.0
					],
					"order": 0
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-9",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-29",
						1
					],
					"midpoints": [
						86.16666666666666,
						243.0,
						38.5,
						243.0
					],
					"order": 1
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-19",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-4",
						0
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-11",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-9",
						1
					],
					"midpoints": [
						153.0,
						338.19140625,
						206.5,
						338.19140625
					]
				}
			},
			{
				"patchline": {
					"destination": [
						"obj-15",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"source": [
						"obj-9",
						0
					],
					"midpoints": [
						38.5,
						296.75,
						305.5703125,
						296.75,
						305.5703125,
						166.671875,
						230.578125,
						166.671875,
						230.578125,
						114.59375,
						149.5,
						114.59375
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-284",
						0
					],
					"destination": [
						"obj-29",
						3
					],
					"disabled": 0,
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-15",
						0
					],
					"destination": [
						"obj-294",
						0
					],
					"disabled": 0,
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-294",
						0
					],
					"destination": [
						"obj-29",
						1
					],
					"disabled": 0,
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-19",
						1
					],
					"destination": [
						"obj-12",
						0
					],
					"disabled": 0,
					"hidden": 0,
					"midpoints": [
						280.28662099999997,
						335.17578125,
						315.979248,
						335.17578125,
						315.979248,
						39.13391244900413,
						150.0,
						39.13391244900413
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-28",
						1
					],
					"destination": [
						"obj-304",
						0
					],
					"disabled": 0,
					"hidden": 0
				}
			}
		]
	}
}
